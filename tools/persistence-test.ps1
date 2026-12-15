param(
 [ValidateSet('Init','Run','Start','Load','SaveQuit','Report')][string]$Action='Report',
 [ValidatePattern('^[A-Za-z0-9-]{1,50}$')][string]$RunName='persistence-control',
 [ValidateRange(1,100)][int]$Cycle=1,
 [ValidateRange(1,100)][int]$Cycles=10,
 [string]$HostSave='', [string]$ClientSave='',
 [ValidateRange(1,100)][int]$ExpectedCharacters=1,
 [switch]$ExplicitSave
)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$root=[IO.Path]::GetFullPath((Join-Path $repo '..\local-test'))
$evidence=Join-Path $root "verification\$RunName"
$state=Get-Content (Join-Path $root 'local-test.json') -Raw | ConvertFrom-Json
$manifest=Join-Path $evidence 'run.json'
$script:startedHere=$false
function Inside($path) {
 $full=[IO.Path]::GetFullPath($path)
 if(!$full.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw "Outside isolated test root: $full"}
 $walk=$full
 while($walk.Length -ge $root.Length) {
  if((Test-Path -LiteralPath $walk) -and ((Get-Item -LiteralPath $walk -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "Linked test path refused: $walk"}
  $walk=Split-Path $walk -Parent
 }
 $full
}
function Read-Shared([string]$path) {
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
 $reader=[IO.StreamReader]::new($stream)
 try {$reader.ReadToEnd()} finally {$reader.Dispose()}
}
function Owned-Characters([string]$text) {
 $squads=@{}
 foreach($row in [regex]::Matches($text,"\[OWNSAVE\] squad file read: squad '([^']+)'[^\r\n]*faction=own chars=(\d+) loaded=1")) {
  $squads[$row.Groups[1].Value]=[int]$row.Groups[2].Value
 }
 if(!$squads.Count){return -1}
 [int](($squads.Values | Measure-Object -Sum).Sum)
}
function Test-LoadReady([string]$text,[int]$expected) {
 ($text -match '\[WORLD\] started') -and (Owned-Characters $text) -eq $expected -and
 ($text -match 'restore own\[restored money=1,research=1,map=1,faction=1,refused=-\]') -and
 !($text -match 'rosterConflict=[1-9]')
}
function Test-LeaveComplete([string]$text,[string]$side) {
 ($text -match 'quit complete - ending the process') -and ($text -match 'leave save COMPLETED:') -and
 ($side -ne 'Host' -or $text -match 'world save stamped:')
}
function Sample($name) {
 $arguments=@((Join-Path $repo 'tools\audit_save_growth.py'),'snapshot')
 foreach($label in $run.roots.PSObject.Properties){$arguments+=@('--root',($label.Name+'='+$label.Value))}
 $arguments+=@('--out',(Join-Path $evidence "$name.json"))
 & python @arguments
 if($LASTEXITCODE -ne 0){throw 'Stopped snapshot was not fully readable; no live-lock exemption is used'}
}
function Command($side,$verb,$expect,$timeout=130) {
 $mod=Inside (Join-Path $root "$side\Game\mods\Shared Wastelands")
 $requestAt=[DateTime]::UtcNow
 [IO.File]::WriteAllText((Join-Path $mod 'shared_wastelands_cmd.txt'),([guid]::NewGuid().ToString('N')+'|'+$verb),[Text.Encoding]::ASCII)
 $deadline=$requestAt.AddSeconds($timeout)
 $last=''
 do {
  Start-Sleep -Milliseconds 250
  $status=Get-Item -LiteralPath (Join-Path $mod 'shared_wastelands_status.txt') -ErrorAction SilentlyContinue
  if($status -and $status.LastWriteTimeUtc -ge $requestAt.AddMilliseconds(-1)) {
   $last=Get-Content -LiteralPath $status.FullName -TotalCount 1
   if($last -match '^error '){throw "$side : $last"}
   if($last -match $expect){Write-Output "$side : $last";return}
  }
 }while([DateTime]::UtcNow -lt $deadline)
 throw "$side timed out: $verb (last status: $last)"
}
function LogPath($side){ Inside (Join-Path $root "$side\Game\mods\Shared Wastelands\shared_wastelands_log.txt") }
function Launcher($action,$log) {
 & pwsh -NoProfile -File (Join-Path $repo 'tools\local-test.ps1') -Action $action *> $log
 if($LASTEXITCODE -ne 0){throw "Launcher $action failed; see $log"}
}
function Start-Cycle($n) {
 Launcher 'Start' (Join-Path $evidence ('cycle-{0:D2}-start.log' -f $n))
 $script:startedHere=$true
 Write-Output 'Waiting for the two copied-game warnings/video launchers to be acknowledged. No game input is automated by this script.'
}
function Load-Cycle($n) {
 $rows=@()
 foreach($side in 'Host','Client') {
  $log=LogPath $side
  $deadline=[DateTime]::UtcNow.AddMinutes(5)
  do {
   $process=@(Get-Process kenshi_x64 -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$root\$side\Game\kenshi_x64.exe"})
   if($process.Count -ne 1){throw "$side process is missing or ambiguous"}
   $fresh=(Test-Path $log) -and (Get-Item $log).LastWriteTimeUtc -ge $process[0].StartTime.ToUniversalTime()
   if($fresh -and (Select-String -LiteralPath $log -Pattern 'plugin ready' -Quiet)){break}
   if([DateTime]::UtcNow -ge $deadline){throw "$side launcher/plugin readiness timed out"}
   Start-Sleep -Milliseconds 500
  }while($true)
  if(Select-String -LiteralPath $log -Pattern '\[WORLD\] started' -Quiet){throw "$side already loaded; cycle was not started from a fresh process"}
  $clock=[Diagnostics.Stopwatch]::StartNew()
  Command $side ('load '+$run.saves.$side) '^ok load '
  $worldAt=$null
  $deadline=[DateTime]::UtcNow.AddSeconds(130)
  do {
   $text=(Read-Shared $log)
   if($null -eq $worldAt -and $text -match '\[WORLD\] started'){$worldAt=$clock.Elapsed.TotalSeconds}
   if(Test-LoadReady $text $run.expectedCharacters){break}
   if([DateTime]::UtcNow -ge $deadline){throw "$side did not restore $($run.expectedCharacters) owned character(s), categories and a conflict-free roster; no save will be requested"}
   Start-Sleep -Milliseconds 250
  }while($true)
  $clock.Stop()
  $rows += [PSCustomObject]@{cycle=$n;side=$side;worldStartedSeconds=$worldAt;ownRestoreSeconds=$clock.Elapsed.TotalSeconds;ownedCharacters=(Owned-Characters $text)}
  Command $side 'roster full' '^ok roster'
  Copy-Item -LiteralPath $log -Destination (Join-Path $evidence ('cycle-{0:D2}-{1}-loaded.log' -f $n,$side))
 }
 $rows | ConvertTo-Json | Set-Content (Join-Path $evidence ('cycle-{0:D2}-load-times.json' -f $n))
 $rows | Format-Table
}
function SaveQuit-Cycle($n) {
 if($ExplicitSave){foreach($side in 'Host','Client'){Command $side "save full-cycle-$n" '^ok save done'}}
 foreach($side in 'Client','Host') {
  if(!(Test-LoadReady (Read-Shared (LogPath $side)) $run.expectedCharacters)){throw "$side failed the pre-exit restored-character gate"}
  Command $side 'quitmenu' '^ok quitmenu'
  $deadline=[DateTime]::UtcNow.AddSeconds(130)
  while(@(Get-Process kenshi_x64 -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$root\$side\Game\kenshi_x64.exe"}).Count) {
   if([DateTime]::UtcNow -gt $deadline){throw "$side did not exit gracefully"};Start-Sleep -Milliseconds 250
  }
  $log=LogPath $side
  $text=(Read-Shared $log)
  if(!(Test-LeaveComplete $text $side)){throw "$side has no completed leave-save/exit evidence (host also requires its world stamp)"}
  Copy-Item -LiteralPath $log -Destination (Join-Path $evidence ('cycle-{0:D2}-{1}-final.log' -f $n,$side))
 }
 Launcher 'DrainAfterQuit' (Join-Path $evidence ('cycle-{0:D2}-stop.log' -f $n))
 $script:startedHere=$false
 $hostKey=(Get-Content -LiteralPath (Join-Path $run.roots.host_profile 'multiplayer-world.key') -TotalCount 1).Split("`t")
 $book=Get-Content -LiteralPath (Join-Path $run.roots.world 'world.gen')
 $profileRow=@($book | Where-Object {$_ -like "p`t$($hostKey[3])`t*"})
 if($profileRow.Count -ne 1 -or [uint64]$hostKey[4] -ne [uint64]($profileRow[0].Split("`t")[2])){throw 'Host save generation does not match the stopped server book'}
 Sample ('cycle-{0:D2}-stopped' -f $n)
 Write-Output "FULL CYCLE $n SAVED AND STOPPED; host generation $($hostKey[4]) matches server"
}
if($Action -eq 'Init') {
 if(Test-Path $evidence){throw 'Run already exists; choose a new RunName. Evidence is never overwritten.'}
 $null=Inside $evidence
 $saves=[ordered]@{}
 foreach($side in 'Host','Client') {
  $name=if($side -eq 'Host'){$HostSave}else{$ClientSave}
  if(!$name -or $name.IndexOfAny([char[]]'\/:') -ge 0 -or $name -in '.','..'){throw 'Supply plain HostSave and ClientSave folder names'}
  $path=Inside (Join-Path $root "$side\Game\save\$name")
  $key=(Get-Content -LiteralPath (Join-Path $path 'multiplayer-world.key') -TotalCount 1).Split("`t")
  if($key.Count -lt 8 -or !$key[3].StartsWith($state.$side+'.')){throw "$side save key does not match the isolated identity"}
  $saves[$side]=$name
 }
 $roots=[ordered]@{host_profile=(Inside (Join-Path $root "Host\Game\save\$HostSave"));client_profile=(Inside (Join-Path $root "Client\Game\save\$ClientSave"));host_data=(Inside (Join-Path $root "$($state.Session)\Host\Data"));client_data=(Inside (Join-Path $root "$($state.Session)\Client\Data"));world=(Inside (Join-Path $root "$($state.Session)\Worlds\solo lab"))}
 New-Item -ItemType Directory -Path $evidence | Out-Null
 $run=[PSCustomObject]@{session=$state.Session;host=$state.Host;client=$state.Client;saves=$saves;roots=[PSCustomObject]$roots;expectedCharacters=$ExpectedCharacters}
 $run | ConvertTo-Json -Depth 5 | Set-Content $manifest
 Sample '00-stopped'
 Write-Output "Initialized $evidence. Run -Action Run -RunName $RunName."
 exit 0
}
$run=Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
if($run.session -ne $state.Session -or $run.host -ne $state.Host -or $run.client -ne $state.Client){throw 'Selected session/identities changed; use a new run rather than mixing evidence'}
foreach($r in $run.roots.PSObject.Properties){$null=Inside $r.Value}
try {
 switch($Action) {
  Start {Start-Cycle $Cycle}
  Load {Load-Cycle $Cycle}
  SaveQuit {SaveQuit-Cycle $Cycle}
  Run {
   for($n=$Cycle;$n -lt $Cycle+$Cycles;$n++) {
    if(Test-Path (Join-Path $evidence ('cycle-{0:D2}-stopped.json' -f $n))){throw 'Completed cycle exists; resume at a new cycle number'}
    Start-Cycle $n
    Load-Cycle $n
    SaveQuit-Cycle $n
   }
  }
  Report {
   Get-ChildItem $evidence -Filter '*-load-times.json' | ForEach-Object {Get-Content $_.FullName -Raw | ConvertFrom-Json} | Format-Table
   $last=Get-ChildItem $evidence -Filter 'cycle-*-stopped.json' | Sort-Object Name | Select-Object -Last 1
   if($last){& python (Join-Path $repo 'tools\audit_save_growth.py') compare (Join-Path $evidence '00-stopped.json') $last.FullName --out (Join-Path $evidence 'growth.json');if($LASTEXITCODE -ne 0){throw 'Comparison failed'}}
  }
 }
} catch {
 foreach($side in 'Host','Client'){if(Test-Path (LogPath $side)){Copy-Item -LiteralPath (LogPath $side) -Destination (Join-Path $evidence ("failed-$side-"+[guid]::NewGuid().ToString('N')+'.log'))}}
 # Stop only the launcher's validated PID/path/start-time records. Never request an autosave after failed readiness.
 if($script:startedHere){Launcher 'Stop' (Join-Path $evidence ('failure-stop-'+[guid]::NewGuid().ToString('N')+'.log'))}
 throw
}
