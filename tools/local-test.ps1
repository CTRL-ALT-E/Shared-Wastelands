param(
    [ValidateSet('Preflight','Prepare','Start','Stop','Status','NewWorld','Verify','RestartAfterQuit','DrainAfterQuit')] [string]$Action = 'Status',
    [string]$GameSource = 'D:\SteamLibrary\steamapps\common\Kenshi',
    [string]$PackageSource = '',
    [string]$PairRoot = ''  # read-only Preflight only
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$root = [IO.Path]::GetFullPath((Join-Path $repo '..\local-test'))
$marker = Join-Path $root 'local-test.json'
function Text($path, $text) { [IO.File]::WriteAllText($path, $text, [Text.UTF8Encoding]::new($false)) }
function State { if (!(Test-Path $marker)) { throw 'Run Prepare first.' }; Get-Content $marker -Raw | ConvertFrom-Json }
function Inside($path) {
    $full = [IO.Path]::GetFullPath($path)
    if (!$full.StartsWith($root + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw "Outside local test root: $full" }
    $full
}
function Inventory($path) {
    if (Test-Path -LiteralPath $path) {
        Get-ChildItem -LiteralPath $path -File -Recurse -Force | ForEach-Object {
            [PSCustomObject]@{Path=$_.FullName; Length=$_.Length; Modified=$_.LastWriteTimeUtc.Ticks}
        } | Sort-Object Path
    }
}
function Protected-Snapshot($source) {
    Inventory $source
    Inventory (Join-Path $env:LOCALAPPDATA 'kenshi')
}
function Protected-Hashes($source) {
    $files = @()
    $files += Get-ChildItem -LiteralPath $source -File | Where-Object { $_.Extension -eq '.cfg' }
    foreach($save in @((Join-Path $source 'save'),(Join-Path $env:LOCALAPPDATA 'kenshi\save'))) {
        if(Test-Path $save) { $files += Get-ChildItem -LiteralPath $save -File -Recurse }
    }
    $files | ForEach-Object { [PSCustomObject]@{Path=$_.FullName; Hash=(Get-FileHash -LiteralPath $_.FullName).Hash} } | Sort-Object Path
}
function Launch($exe, $arguments, $working, $profile) {
    $exe = Inside $exe
    $working = Inside $working
    if ($profile) { $profile = Inside $profile }
    $tag = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
    $logs = Inside (Join-Path $root 'process-logs')
    $request = @{root=$root; exe=$exe; arguments=@($arguments); working=$working; profile=$profile;
                 output=(Join-Path $logs ($tag+'.stdout.log')); error=(Join-Path $logs ($tag+'.stderr.log'))}
    $result = $request | ConvertTo-Json -Compress | & python (Join-Path $PSScriptRoot 'local-test-launch.py')
    if ($LASTEXITCODE -ne 0) { throw "Failed to launch isolated $exe" }
    $childId = ($result | ConvertFrom-Json).pid
    $p = Get-Process -Id $childId -ErrorAction Stop
    [PSCustomObject]@{Id=$p.Id; Path=$exe; Started=$p.StartTime.ToUniversalTime().Ticks}
}

function Open-StopRequest($path) {
    # The server watcher can rename immediately after creation, before Dispose.
    [IO.File]::Open($path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write,
        ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
}
function Running {
    $file = Join-Path $root 'processes.json'
    if (Test-Path $file) {
        Get-Content $file -Raw | ConvertFrom-Json | Where-Object {
            $null = Inside $_.Path
            $p = Get-Process -Id $_.Id -ErrorAction SilentlyContinue
            $p -and $p.Path -eq $_.Path -and $p.StartTime.ToUniversalTime().Ticks -eq $_.Started
        }
    }
}
function New-World($state) {
    if (@(Running).Count) { throw 'Stop the test processes before creating a new world.' }
    $state.Session = 'session-' + (Get-Date -Format yyyyMMdd-HHmmss) + '-' + [guid]::NewGuid().ToString('N').Substring(0,6)
    foreach($side in @('Host','Client')) {
        $game = Join-Path $root "$side\Game"
        $data = Inside (Join-Path $root "$($state.Session)\$side\Data")
        $save = Inside (Join-Path $game 'save')
        foreach($dir in @($data,$save,(Join-Path $root "$($state.Session)\Worlds"))) { New-Item -ItemType Directory -Force $dir | Out-Null }
        $role = if($side -eq 'Host') {'host'} else {'client'}
        $lines = @("role=$role",'host=127.0.0.1:27771','store=127.0.0.1:27770','world=Solo Lab',
            "playername=Lab $side","playerid=$($state.$side)","datadir=$data","saveroot=$save",
            "storedir=$(Join-Path $root "$($state.Session)\Worlds")",'routerport=0','bugrelay=test')
        Text (Join-Path $game 'mods\Shared Wastelands\shared_wastelands.cfg') ($lines -join [Environment]::NewLine)
    }
    $state | ConvertTo-Json | Set-Content $marker
    Write-Output "Created disposable $($state.Session). Earlier sessions are retained."
}
function Test-LocalPair($source, $pair) {
    # Never start Steam, change accounts, or supply a substitute application ID.
    $issues = [Collections.Generic.List[string]]::new()
    $manifest = Join-Path $source '..\..\appmanifest_233860.acf'
    if (!(Test-Path -LiteralPath $manifest -PathType Leaf) -or
        (Get-Content -Raw -LiteralPath $manifest) -notmatch '"appid"\s+"233860"' -or
        (Get-Content -Raw -LiteralPath $manifest) -notmatch '"installdir"\s+"Kenshi"' -or
        (Split-Path $source -Leaf) -ne 'Kenshi') {
        $issues.Add('Expected the installed Steam Kenshi directory and its app manifest.')
    }
    $client = Get-ItemPropertyValue 'HKCU:\Software\Valve\Steam' SteamPath -ErrorAction SilentlyContinue
    if (!$client -or !(Test-Path "$client\steam.exe" -PathType Leaf) -or
        !(Test-Path "$client\steamclient64.dll" -PathType Leaf)) {
        $issues.Add('Registered Steam client or its x64 runtime is missing.')
    } elseif (!(Get-Process steam -ErrorAction SilentlyContinue | Where-Object Path -eq ([IO.Path]::GetFullPath("$client\steam.exe")))) {
        $issues.Add('Registered Steam client is not running. No game will be launched.')
    }
    if ($env:SteamAppId -or $env:SteamGameId) {
        $issues.Add('Unexpected inherited Steam launch context. Use a normal terminal without app ID overrides.')
    }
    foreach($name in 'kenshi_x64.exe','steam_api64.dll','CSteamworks.dll') {
        $original = Join-Path $source $name
        if (!(Test-Path -LiteralPath $original -PathType Leaf)) { $issues.Add("Missing installed $name"); continue }
        $hash = (Get-FileHash -LiteralPath $original).Hash
        foreach ($side in 'Host','Client') {
            $file = Join-Path $pair "$side\Game\$name"
            if (!(Test-Path -LiteralPath $file -PathType Leaf) -or (Get-FileHash -LiteralPath $file).Hash -ne $hash) {
                $issues.Add("$side missing or stale $name")
            }
        }
    }
    foreach ($side in 'Host','Client') {
        $game = Join-Path $pair "$side\Game"
        if ((Test-Path "$game\steam_appid.txt") -or !(Test-Path "$game\settings.cfg") -or
            (Get-Content "$game\settings.cfg" -Raw) -notmatch '(?m)^User save location=0\r?$') {
            $issues.Add("$side has an app ID override or lacks local save isolation.")
        }
    }
    $exe = Join-Path $pair 'Host\Game\mods\Shared Wastelands\SharedWastelandsServer.exe'
    # Older builds may ignore unknown flags. Refuse before they can bind a wildcard socket.
    if (!(Test-Path -LiteralPath $exe -PathType Leaf) -or
        ![Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($exe)).Contains("--loopback-only`0")) {
        $issues.Add('Stage a rebuilt server supporting --loopback-only.')
    }
    if (Get-Process kenshi_x64 -ErrorAction SilentlyContinue) { $issues.Add('Kenshi is already open. No additional instance started.') }
    if ($issues.Count) { throw ($issues -join [Environment]::NewLine) }
    Write-Output 'Local dependencies checked. Steam login and simultaneous game support cannot be verified offline.'
}
function Wait-LocalSocket($processId) {
    $limit=[DateTime]::UtcNow.AddSeconds(30)
    do {
        $null=Get-Process -Id $processId -ErrorAction Stop
        $udp=@(Get-NetUDPEndpoint -OwningProcess $processId -ErrorAction SilentlyContinue)
        if ($udp.Count -eq 1 -and $udp[0].LocalAddress -eq '127.0.0.1' -and $udp[0].LocalPort -eq 27770) { return }
        if ($udp.Count) { throw 'Unexpected world server endpoint.' }
        Start-Sleep -Milliseconds 250
    } while ([DateTime]::UtcNow -lt $limit)
    throw 'No loopback world server socket within 30 seconds.'
}
function Wait-TestGame($record,$side,$stage,$seconds=120) {
    $clock=[Diagnostics.Stopwatch]::StartNew()
    $game=Split-Path $record.Path
    $log=Join-Path $game 'mods\Shared Wastelands\shared_wastelands_log.txt'
    do {
        $p=Get-Process -Id $record.Id -ErrorAction Stop
        if ($p.Path -ne $record.Path -or $p.StartTime.ToUniversalTime().Ticks -ne $record.Started) {
            throw "$side process changed. Check Status."
        }
        if ($p.MainWindowTitle -eq 'Steam Error') {
            throw "$side reported a Steam error. Further launches stopped. Check Status before retrying."
        }
        if ($stage -eq 'window' -and $p.MainWindowTitle -match '^Kenshi\b') { return }
        $file=Get-Item -LiteralPath $log -ErrorAction SilentlyContinue
        if ($file -and $file.LastWriteTimeUtc.Ticks -ge $record.Started -and
            (Select-String -LiteralPath $log -SimpleMatch 'kenshi-coop: plugin ready' -Quiet)) {
            Write-Output ('{0} plugin ready after {1:N1}s' -f $side,([DateTime]::UtcNow-$p.StartTime.ToUniversalTime()).TotalSeconds)
            return
        }
        Start-Sleep -Milliseconds 250
    } while ($clock.Elapsed.TotalSeconds -lt $seconds)
    throw "$side did not reach $stage in $seconds seconds. Check the game window and Status. No automatic retry."
}
switch($Action) {
    Preflight {
        if ($PairRoot) { Test-LocalPair $GameSource $PairRoot }
        else { Test-LocalPair (State).Source $root }
    }
    Prepare {
        if(Test-Path $marker) { throw 'Already prepared. Use Start or NewWorld.' }
        $GameSource = (Resolve-Path $GameSource).Path
        if($GameSource.StartsWith($root,[StringComparison]::OrdinalIgnoreCase)) { throw 'Source cannot be inside test root.' }
        $package = if ($PackageSource) { (Resolve-Path -LiteralPath $PackageSource).Path } else { Join-Path $repo 'build\package\shared-wastelands\Shared Wastelands' }
        if(!(Test-Path "$package\SharedWastelands.dll")) { throw 'Verified Windows package is required (build/package/shared-wastelands or -PackageSource).' }
        New-Item -ItemType Directory -Force $root | Out-Null
        Protected-Snapshot $GameSource | ConvertTo-Json -Depth 3 | Set-Content (Join-Path $root 'protected-before.json')
        Protected-Hashes $GameSource | ConvertTo-Json -Depth 3 | Set-Content (Join-Path $root 'save-hashes-before.json')
        $dlls = @('CSteamworks.dll','CompressToolsLib.dll','cudart64_30_9.dll','D3DCompiler_43.dll','d3dx11_43.dll',
            'DialogConditionControl.dll','MyGUIEngine_x64.dll','NxCharacter.dll','OgreMain_x64.dll','OgreMeshLodGenerator_x64.dll',
            'OgreOverlay_x64.dll','OIS64.dll','PhysXCooking64.dll','PhysXCore64.dll','physxcudart_20.dll','PhysXDevice64.dll',
            'PhysXLoader64.dll','Plugin_OctreeSceneManager_x64.dll','Plugin_ParticleUniverse_x64.dll','Plugin_Terrain_x64.dll',
            'PropertyGrid.dll','RenderSystem_Direct3D11_x64.dll','SkyX_x64.dll','steam_api64.dll','steam_api.dll',
            'libeay32.dll','ssleay32.dll')
        foreach($side in @('Host','Client')) {
            $game = Inside (Join-Path $root "$side\Game")
            New-Item -ItemType Directory -Force $game | Out-Null
            foreach($name in @('data','locale')) {
                & robocopy (Join-Path $GameSource $name) (Join-Path $game $name) /E /XJ /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
                if($LASTEXITCODE -ge 8) { throw "Copy failed for $side $name." }
            }
            foreach($name in (@('kenshi_x64.exe','resources.cfg','controls.cfg','lod_generator.cfg','Dictionary.txt','Dictionary_custom.txt') + $dlls)) {
                $from = Join-Path $GameSource $name
                if(Test-Path $from) { Copy-Item -LiteralPath $from -Destination $game }
            }
            $graphics = (Get-Content "$GameSource\kenshi.cfg" -Raw) -replace '(?m)^Video Mode=.*','Video Mode=960 x 600 @ 32-bit colour' -replace '(?m)^Full Screen=.*','Full Screen=No'
            Text "$game\kenshi.cfg" $graphics
            $settings = (Get-Content "$GameSource\settings.cfg" -Raw) -replace '(?m)^User save location=.*','User save location=0' -replace '(?m)^continue=.*','continue=' -replace '(?m)^Auto save=.*','Auto save=0'
            Text "$game\settings.cfg" $settings
            Text "$game\data\mods.cfg" ('Shared Wastelands.mod' + [Environment]::NewLine)
            New-Item -ItemType Directory -Force "$game\mods" | Out-Null
            Copy-Item $package "$game\mods" -Recurse
            Copy-Item "$package\SharedWastelandsLoader.dll" $game
            $plugins = Get-Content "$GameSource\Plugins_x64_vanilla.cfg" -Raw
            Text "$game\Plugins_x64.cfg" ($plugins + [Environment]::NewLine + 'Plugin=SharedWastelandsLoader' + [Environment]::NewLine)
            foreach($dir in @('AppData\Local','AppData\Roaming','Temp','Documents')) { New-Item -ItemType Directory -Force (Join-Path $root "$side\Profile\$dir") | Out-Null }
        }
        $state=[PSCustomObject]@{Source=$GameSource; Host=[guid]::NewGuid().ToString('N'); Client=[guid]::NewGuid().ToString('N'); Session=''}
        New-World $state
        foreach($name in @('Preflight','Start','Stop','Status','NewWorld','Verify','RestartAfterQuit')) {
            $command = @('@echo off', ('pwsh -NoProfile -File "{0}" -Action {1}' -f $PSCommandPath,$name),'pause') -join [Environment]::NewLine
            Text (Join-Path $root "$name.cmd") $command
        }
        Write-Output "Prepared $root"
    }
    NewWorld { New-World (State) }
    Start {
        $state=State
        if(@(Running).Count) { throw 'Local test processes already running.' }
        foreach($port in @(27770,27771)) { if(Get-NetUDPEndpoint -LocalPort $port -ErrorAction SilentlyContinue) { throw "UDP port $port is already occupied." } }
        Test-LocalPair $state.Source $root
        $hostGame=Inside (Join-Path $root 'Host\Game')
        $worlds=Inside (Join-Path $root "$($state.Session)\Worlds")
        $processes=@()
        $arguments=@('--root',$worlds,'--world','Solo Lab','--port','27770','--no-router','--loopback-only','--keep-running')
        $processes+=Launch "$hostGame\mods\Shared Wastelands\SharedWastelandsServer.exe" $arguments $hostGame $null
        $processes | ConvertTo-Json | Set-Content (Join-Path $root 'processes.json')
        try { Wait-LocalSocket $processes[0].Id }
        catch {
            $p=Get-Process -Id $processes[0].Id -ErrorAction SilentlyContinue
            if ($p -and $p.Path -eq $processes[0].Path -and $p.StartTime.ToUniversalTime().Ticks -eq $processes[0].Started) {
                # Never kill a world while it may be restoring or saving records.
                $request = Inside (Join-Path $worlds 'solo lab/stop.request')
                if (Test-Path (Split-Path $request)) { (Open-StopRequest $request).Dispose() }
                Write-Warning 'Check Status for server shutdown before retrying.'
            }
            throw
        }
        foreach($side in @('Host','Client')) {
            $game=Inside (Join-Path $root "$side\Game")
            if((Get-Content "$game\settings.cfg" -Raw) -notmatch '(?m)^User save location=0\r?$') { throw "Local save setting changed for $side." }
            # Test commands are process-local requests: never replay a prior save/quit on restart.
            Text "$game\mods\Shared Wastelands\shared_wastelands_cmd.txt" ''
            $processes+=Launch "$game\kenshi_x64.exe" @('-nolauncher') $game (Inside (Join-Path $root "$side\Profile"))
            $processes | ConvertTo-Json | Set-Content (Join-Path $root 'processes.json')
            # Let the two games load in parallel once the host has a Kenshi window.
            if ($side -eq 'Host') { Wait-TestGame $processes[-1] $side window 60 }
        }
        Wait-TestGame $processes[2] Client plugin
        Wait-TestGame $processes[1] Host plugin
        $processes | Format-Table
    }
    { $_ -in @('RestartAfterQuit','DrainAfterQuit') } {
        $state = State
        if ($state.Session -cnotmatch '^session-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}$') {
            throw 'Restart: invalid disposable session name.'
        }
        $active = @(Running)
        $serverPath = Inside (Join-Path $root 'Host/Game/mods/Shared Wastelands/SharedWastelandsServer.exe')
        $records = @(Get-Content -LiteralPath (Join-Path $root 'processes.json') -Raw | ConvertFrom-Json)
        $expected = @($serverPath, (Inside (Join-Path $root 'Host/Game/kenshi_x64.exe')), (Inside (Join-Path $root 'Client/Game/kenshi_x64.exe')))
        if (Compare-Object $expected @($records.Path)) { throw 'Quit stage: incomplete launcher records. Check Status.' }
        foreach ($side in @('Host','Client')) {
            if ($active.Path -contains (Inside (Join-Path $root "$side/Game/kenshi_x64.exe"))) {
                throw "Quit stage: $side game is still running. Finish saving and exit through its menu."
            }
        }
        if ($active.Count -ne 1 -or $active[0].Path -ne $serverPath) {
            throw 'Server stage: expected the recorded Solo Lab server alone. Check Status.'
        }
        $world = Join-Path $root "$($state.Session)/Worlds/solo lab"
        for ($dir = Get-Item -LiteralPath $world; $dir; $dir = $dir.Parent) {
            if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Server stage: linked directory in test world path: $dir"
            }
            if ($dir.FullName -eq $root) { break }
        }
        $request = Join-Path $world 'stop.request'
        Write-Output "Stopping the server for $($state.Session) through its save-and-exit request."
        # CreateNew refuses an existing request, including a link, without modifying it.
        (Open-StopRequest $request).Dispose()
        $timer = [Diagnostics.Stopwatch]::StartNew()
        while (@(Running).Count) {
            if ($timer.Elapsed.TotalSeconds -ge 120) {
                throw 'Server exit stage timed out. Inspect the server log and Status before starting again.'
            }
            Start-Sleep -Milliseconds 500
        }
        if ((State).Session -ne $state.Session) { throw 'Restart stage: the selected session changed.' }
        if (Test-Path -LiteralPath $request) { throw 'Server exit stage: stop.request was not consumed. Inspect the server log.' }
        if ($Action -eq 'RestartAfterQuit') {
            Write-Output "Restarting $($state.Session). Load the host profile first, then the client."
            & $PSCommandPath -Action Start
        } else { Write-Output 'Server drained; test games remain stopped.' }
    }
    Stop {
        # Match PID, executable path and creation time before stopping a process.
        foreach($item in @(Running)) { Stop-Process -Id $item.Id }
        Write-Output 'Stopped local test processes. Disposable session files were retained.'
    }
    Status {
        State | Format-List
        @(Running) | Format-Table
        foreach($side in @('Host','Client')) {
            $log=Join-Path $root "$side\Game\mods\Shared Wastelands\shared_wastelands_log.txt"
            if(Test-Path $log) { Write-Output $side; Get-Content $log -Tail 8 }
        }
    }
    Verify {
        $state=State
        $before=@(Get-Content (Join-Path $root 'protected-before.json') -Raw | ConvertFrom-Json)
        $after=@(Protected-Snapshot $state.Source)
        $changes=Compare-Object $before $after -Property Path,Length,Modified
        if($changes) { $changes | Format-Table; throw 'Protected installation or existing save metadata changed.' }
        $hashes=@(Get-Content (Join-Path $root 'save-hashes-before.json') -Raw | ConvertFrom-Json)
        if(Compare-Object $hashes @(Protected-Hashes $state.Source) -Property Path,Hash) { throw 'Protected save or configuration contents changed.' }
        if($state.Host -eq $state.Client) { throw 'Player identities collide.' }
        foreach($side in @('Host','Client')) {
            $game=Inside (Join-Path $root "$side\Game")
            if(@(Get-ChildItem $game -Recurse -Force -Attributes ReparsePoint).Count) { throw 'Shared filesystem link found in test installation.' }
        }
        Write-Output 'PASS: separate identities, full asset copies, and unchanged installed-game/existing-save inventory.'
    }
}
