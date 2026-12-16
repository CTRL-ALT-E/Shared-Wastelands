"""Offline launcher safety checks; never starts Kenshi or reads an installed game.

Run: python tools/test_local_test.py (PowerShell 7 required).
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(shutil.which('pwsh'), 'PowerShell 7 required')
class LocalTestLauncher(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sw-local-launcher-')
        base = Path(self.temp.name)
        self.script = base / 'repo' / 'tools' / 'local-test.ps1'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(Path(__file__).with_name('local-test.ps1'), self.script)
        self.root = base / 'local-test'
        self.root.mkdir()
        self.state = dict(Source='unused', Host='identity-host', Client='identity-client', Session='old-session')
        (self.root / 'local-test.json').write_text(json.dumps(self.state))
        for side in ('Host', 'Client'):
            (self.root / side / 'Game' / 'mods' / 'Shared Wastelands').mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def run_action(self, action):
        return subprocess.run(['pwsh', '-NoProfile', '-File', str(self.script), '-Action', action],
                              capture_output=True, text=True)

    def test_new_world_retains_data_and_separates_profiles(self):
        old = self.root / 'old-session' / 'keep.txt'
        old.parent.mkdir()
        old.write_text('retain this world')
        result = self.run_action('NewWorld')
        self.assertEqual(result.returncode, 0, result.stderr)
        state = json.loads((self.root / 'local-test.json').read_text())
        self.assertEqual((state['Host'], state['Client']), ('identity-host', 'identity-client'))
        self.assertNotEqual(state['Session'], 'old-session')
        self.assertEqual(old.read_text(), 'retain this world')
        for side, role in [('Host', 'host'), ('Client', 'client')]:
            cfg = dict(line.split('=', 1) for line in
                       (self.root / side / 'Game' / 'mods' / 'Shared Wastelands' /
                        'shared_wastelands.cfg').read_text().splitlines())
            self.assertEqual(cfg['role'], role)
            self.assertEqual(cfg['playerid'], state[side])
            self.assertEqual(Path(cfg['datadir']), self.root / state['Session'] / side / 'Data')
            self.assertEqual(Path(cfg['saveroot']), self.root / side / 'Game' / 'save')
            self.assertNotIn('profile', cfg)  # no shared Profile1 name overriding the distinct names
            self.assertEqual(cfg['routerport'], '0')

    def test_prepare_refuses_existing_environment(self):
        before = (self.root / 'local-test.json').read_bytes()
        result = self.run_action('Prepare')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Already prepared', result.stderr)
        self.assertEqual(before, (self.root / 'local-test.json').read_bytes())

    def test_stop_refuses_process_path_outside_test_root(self):
        # A malformed process record must never allow Stop to target this Python runner.
        (self.root / 'processes.json').write_text(json.dumps([
            dict(Id=os.getpid(), Path=sys.executable, Started=0)]))
        result = self.run_action('Stop')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Outside local test root', result.stderr)

    def restart_fixture(self, mode, action='RestartAfterQuit'):
        self.state['Session'] = 'session-20261212-010203-abcdef'
        (self.root / 'local-test.json').write_text(json.dumps(self.state))
        world = self.root / self.state['Session'] / 'Worlds' / 'solo lab'
        world.mkdir(parents=True)
        request = world / 'stop.request'
        if mode == 'pending':
            request.write_text('existing request')
        paths = [self.root / 'Host/Game/mods/Shared Wastelands/SharedWastelandsServer.exe']
        paths.extend(self.root / side / 'Game/kenshi_x64.exe' for side in ('Host', 'Client'))
        records = [dict(Id=i, Path=str(p), Started=100) for i, p in enumerate(paths, 1)]
        (self.root / 'processes.json').write_text(json.dumps(records))
        # Substitute process observations and the server's file consumer. A busy port
        # in the real Start action marks dispatch without launching any programs.
        env = dict(os.environ, SW_FIXTURE=str(self.root), SW_SCRIPT=str(self.script),
                   SW_REQUEST=str(request), SW_MODE=mode, SW_ACTION=action)
        driver = """
        function Get-Process($Id) {
            if (($Id -eq 1 -and !$global:exited) -or ($Id -eq 3 -and $env:SW_MODE -eq 'busy')) {
                $record = (Get-Content (Join-Path $env:SW_FIXTURE processes.json) -Raw | ConvertFrom-Json)[$Id-1]
                [pscustomobject]@{Path=$record.Path; StartTime=[datetime]::new(100,[DateTimeKind]::Utc)}
            }
        }
        function Start-Sleep {
            if (!(Test-Path -LiteralPath $env:SW_REQUEST)) { throw 'fixture: missing stop request' }
            if ($env:SW_MODE -eq 'drain') {
                Move-Item -LiteralPath $env:SW_REQUEST -Destination ($env:SW_REQUEST + '.taken')
            }
            $global:exited=$true
        }
        function Get-NetUDPEndpoint { 'fixture port in use' }
        & $env:SW_SCRIPT -Action $env:SW_ACTION
        """
        result = subprocess.run(['pwsh', '-NoProfile', '-Command', driver], env=env,
                                capture_output=True, text=True, timeout=15)
        return request, result

    def test_restart_dispatches_same_session_after_server_consumes_request(self):
        request, result = self.restart_fixture('drain')
        self.assertIn('UDP port 27770 is already occupied', result.stderr)
        self.assertTrue(request.with_suffix('.request.taken').is_file())
        self.assertEqual(json.loads((self.root / 'local-test.json').read_text()), self.state)

    def test_restart_refuses_live_client_before_server_request(self):
        request, result = self.restart_fixture('busy')
        self.assertIn('Client game is still running', result.stderr)
        self.assertFalse(request.exists())

    def test_restart_refuses_unconsumed_stop(self):
        request, result = self.restart_fixture('crash')
        self.assertIn('stop.request was not consumed', result.stderr)
        self.assertTrue(request.is_file())

    def test_restart_preserves_existing_request(self):
        request, result = self.restart_fixture('pending')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(request.read_text(), 'existing request')
        self.assertNotIn('Restarting', result.stdout)

    def test_drain_stops_without_starting_new_games(self):
        request, result = self.restart_fixture('drain', 'DrainAfterQuit')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(request.with_suffix('.request.taken').is_file())
        self.assertNotIn('UDP port', result.stderr)

    def test_stop_handle_allows_server_rename_before_writer_closes(self):
        env = dict(os.environ, SW_SCRIPT=str(self.script), SW_FIXTURE=str(self.root))
        driver = r"""
        $ErrorActionPreference='Stop'
        $tokens=$null;$errors=$null
        $ast=[Management.Automation.Language.Parser]::ParseFile($env:SW_SCRIPT,[ref]$tokens,[ref]$errors)
        $node=$ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Open-StopRequest'},$false)
        . ([scriptblock]::Create($node[0].Extent.Text))
        $path=Join-Path $env:SW_FIXTURE 'handoff.request'
        $handle=Open-StopRequest $path
        try { Move-Item -LiteralPath $path -Destination ($path+'.taken') } finally {$handle.Dispose()}
        if(!(Test-Path -LiteralPath ($path+'.taken'))){throw 'Server handoff failed'}
        """
        result = subprocess.run(['pwsh', '-NoProfile', '-Command', driver], env=env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_preflight_blocks_old_server_and_offline_steam(self):
        env = dict(os.environ, SW_SCRIPT=str(self.script), SW_PAIR=str(self.root))
        for key in ('SteamAppId', 'SteamGameId'):
            env.pop(key, None)
        source = self.root / 'steamapps' / 'common' / 'Kenshi'
        source.mkdir(parents=True)
        (source.parents[1] / 'appmanifest_233860.acf').write_text('"appid" "233860"\n"installdir" "Kenshi"')
        for name in ('steam.exe', 'steamclient64.dll'):
            (self.root / name).touch()
        for game in (source, self.root / 'Host/Game', self.root / 'Client/Game'):
            for name in ('kenshi_x64.exe', 'steam_api64.dll', 'CSteamworks.dll'):
                (game / name).write_bytes(b'test')
            (game / 'settings.cfg').write_text('User save location=0\n')
        server = self.root / 'Host/Game/mods/Shared Wastelands/SharedWastelandsServer.exe'
        server.write_bytes(b'legacy')
        driver = r"""
        function Get-ItemPropertyValue { $env:SW_PAIR }
        function Get-Process($Name) {
            if ($Name -eq 'steam' -and $env:SW_CONNECTED -eq '1') {
                [pscustomobject]@{Path=(Join-Path $env:SW_PAIR 'steam.exe')}
            }
        }
        & $env:SW_SCRIPT -Action Preflight -PairRoot $env:SW_PAIR -GameSource "$env:SW_PAIR/steamapps/common/Kenshi"
        """
        def check(connected):
            return subprocess.run(['pwsh', '-NoProfile', '-Command', driver],
                                  env=dict(env, SW_CONNECTED=str(connected)), capture_output=True, text=True)
        self.assertIn('--loopback-only', check(1).stderr)
        server.write_bytes(b'--loopback-only\0')
        self.assertIn('not running', check(0).stderr)
        result = check(1)
        self.assertEqual(result.returncode, 0, result.stderr)
        (self.root / 'Client/Game/steam_api64.dll').write_bytes(b'wrong')
        self.assertIn('stale steam_api64.dll', check(1).stderr)
        self.assertFalse((self.root / 'processes.json').exists())

    def test_readiness_rejects_stale_log_and_detects_modal(self):
        driver = r"""
        $ErrorActionPreference='Stop'
        $tokens=$null;$errors=$null
        $ast=[Management.Automation.Language.Parser]::ParseFile($env:SW_SCRIPT,[ref]$tokens,[ref]$errors)
        $node=$ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Wait-TestGame'},$false)
        . ([scriptblock]::Create($node[0].Extent.Text))
        function Get-Process { $fake }
        $fake=[pscustomobject]@{StartTime=[DateTime]::UtcNow.AddSeconds(-5);Path="$env:SW_PAIR/Host/Game/kenshi_x64.exe";MainWindowTitle='Kenshi 1.0.68'}
        $rec=@{Path=$fake.Path;Id=42;Started=$fake.StartTime.Ticks}
        $log="$env:SW_PAIR/Host/Game/mods/Shared Wastelands/shared_wastelands_log.txt"
        'kenshi-coop: plugin ready' | Set-Content $log
        Wait-TestGame $rec Host plugin 0
        (Get-Item $log).LastWriteTimeUtc=$fake.StartTime.AddDays(-1)
        Wait-TestGame $rec Host window 0
        try {Wait-TestGame $rec Host plugin 0;throw 'accepted stale log'} catch {if($_ -notmatch 'did not reach'){throw}}
        $fake.MainWindowTitle='Steam Error'
        try {Wait-TestGame $rec Host window 0;throw 'accepted modal'} catch {if($_ -notmatch 'reported a Steam error'){throw}}
        $rec.Started++
        try {Wait-TestGame $rec Host window 0;throw 'accepted reused PID'} catch {if($_ -notmatch 'process changed'){throw}}
        exit 0
        """
        result = subprocess.run(['pwsh', '-NoProfile', '-Command', driver], capture_output=True,
                                env=dict(os.environ, SW_SCRIPT=str(self.script), SW_PAIR=str(self.root)), text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_powershell_syntax(self):
        script = str(self.script).replace("'", "''")
        result = subprocess.run(['pwsh', '-NoProfile', '-Command',
            "$tokens=$null; $errors=$null; "
            f"$null=[Management.Automation.Language.Parser]::ParseFile('{script}',[ref]$tokens,[ref]$errors); "
            'if($errors.Count){$errors | Out-String | Write-Error; exit 1}'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
