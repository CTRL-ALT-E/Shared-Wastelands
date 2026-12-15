"""Offline checks for persistence-runner readiness and safety; never launches a game."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORLD = "[WORLD] started: role=host by=load\n"
RESTORE = "[OWNSAVE] mmo3 restore own[restored money=1,research=1,map=1,faction=1,refused=-]\n"
CHAR = "[OWNSAVE] squad file read: squad 'Nameless_0' key=x faction=own chars=1 loaded=1 rosterConflict=0\n"


@unittest.skipUnless(shutil.which('pwsh'), 'PowerShell 7 required')
class RunnerChecks(unittest.TestCase):
    def check_ready(self, text, expected, count=1):
        output = ROOT / 'build' / 'validation'
        output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='runner-check-', dir=output) as folder:
            folder = Path(folder)
            (folder / 'case.json').write_text(json.dumps(dict(text=text, expected=expected, count=count)))
            (folder / 'check.ps1').write_text(r"""
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:SW_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Runner syntax errors'}
foreach($name in 'Owned-Characters','Test-LoadReady') {
 $node=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false) | Where-Object {$_.Name -eq $name})
 if($node.Count -ne 1){throw 'Function missing or ambiguous'}
 . ([scriptblock]::Create($node[0].Extent.Text))
}
$case=Get-Content (Join-Path $PSScriptRoot 'case.json') -Raw | ConvertFrom-Json
$actual=Test-LoadReady $case.text $case.count
if([bool]$actual -ne [bool]$case.expected){throw "Incorrect readiness: $actual"}
""")
            result = subprocess.run(['pwsh', '-NoProfile', '-File', str(folder / 'check.ps1')],
                                    env=dict(os.environ, SW_RUNNER=str(ROOT / 'tools/persistence-test.ps1')),
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_world_started_alone_is_not_ready(self):
        self.check_ready(WORLD, False)

    def test_missing_or_empty_character_is_not_ready(self):
        self.check_ready(WORLD + RESTORE + CHAR.replace('chars=1', 'chars=0'), False)

    def test_partial_category_restore_is_not_ready(self):
        self.check_ready(WORLD + RESTORE.replace('faction=1', 'faction=0') + CHAR, False)

    def test_complete_restore_is_ready(self):
        self.check_ready(WORLD + RESTORE + CHAR, True)

    def test_repeated_squad_read_does_not_double_count(self):
        self.check_ready(WORLD + RESTORE + CHAR + CHAR, True)

    def test_new_empty_read_invalidates_prior_character(self):
        self.check_ready(WORLD + RESTORE + CHAR + CHAR.replace('chars=1', 'chars=0'), False)

    def test_roster_conflict_refuses_ready(self):
        self.check_ready(WORLD + RESTORE + CHAR.replace('rosterConflict=0', 'rosterConflict=1'), False)

    def test_multiple_squads_sum_expected_characters(self):
        self.check_ready(WORLD + RESTORE + CHAR + CHAR.replace('Nameless_0', 'Nameless_1'), True, 2)


@unittest.skipUnless(shutil.which('pwsh'), 'PowerShell 7 required')
class RunnerInitChecks(unittest.TestCase):
    def setUp(self):
        output = ROOT / 'build' / 'validation'
        output.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='runner-init-', dir=output)
        base = Path(self.temp.name)
        self.script = base / 'repo/tools/persistence-test.ps1'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / 'tools/persistence-test.ps1', self.script)
        shutil.copyfile(ROOT / 'tools/audit_save_growth.py', self.script.with_name('audit_save_growth.py'))
        self.root = base / 'local-test'
        self.root.mkdir()
        self.state = dict(Session='session-fixture', Host='host-id', Client='client-id')
        (self.root / 'local-test.json').write_text(json.dumps(self.state))
        for side in ('Host', 'Client'):
            save = self.root / side / 'Game/save' / side
            save.mkdir(parents=True)
            (save / 'multiplayer-world.key').write_text(
                '\t'.join(['kcworld2', 'Solo Lab', side, self.state[side] + '.1', '1', '1', '0', 'world-id']))
            (self.root / 'session-fixture' / side / 'Data').mkdir(parents=True)
        (self.root / 'session-fixture/Worlds/solo lab').mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def init(self, host='Host'):
        return subprocess.run(['pwsh', '-NoProfile', '-File', str(self.script), '-Action', 'Init',
                               '-RunName', 'fixture', '-HostSave', host, '-ClientSave', 'Client'],
                              capture_output=True, text=True)

    def test_init_snapshots_five_named_roots_without_launching(self):
        result = self.init()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = self.root / 'verification/fixture/00-stopped.json'
        snapshot = json.loads(path.read_text(encoding='utf-8-sig'))
        self.assertEqual(len(snapshot['roots']), 5)
        self.assertTrue(snapshot['complete'])
        self.assertTrue(snapshot['content_complete'])
        self.assertFalse((self.root / 'processes.json').exists())

    def test_init_refuses_evidence_overwrite(self):
        self.assertEqual(self.init().returncode, 0)
        manifest = self.root / 'verification/fixture/run.json'
        before = manifest.read_bytes()
        result = self.init()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Run already exists', result.stderr)
        self.assertEqual(manifest.read_bytes(), before)

    def test_init_refuses_identity_mismatch(self):
        key = self.root / 'Host/Game/save/Host/multiplayer-world.key'
        key.write_text(key.read_text().replace('host-id.1', 'foreign-id.1'))
        result = self.init()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('does not match the isolated identity', result.stderr)

    def test_init_refuses_save_path_traversal(self):
        result = self.init('../outside')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('plain HostSave and ClientSave', result.stderr)


if __name__ == '__main__':
    unittest.main()
