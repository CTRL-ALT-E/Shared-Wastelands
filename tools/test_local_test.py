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

    def test_powershell_syntax(self):
        script = str(self.script).replace("'", "''")
        result = subprocess.run(['pwsh', '-NoProfile', '-Command',
            "$tokens=$null; $errors=$null; "
            f"$null=[Management.Automation.Language.Parser]::ParseFile('{script}',[ref]$tokens,[ref]$errors); "
            'if($errors.Count){$errors | Out-String | Write-Error; exit 1}'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
