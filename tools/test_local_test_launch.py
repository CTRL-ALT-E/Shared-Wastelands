"""Check detached launcher file handles, isolation and scope without starting a game."""
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('local_launch', ROOT / 'tools/local-test-launch.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DetachedLaunch(unittest.TestCase):
    def setUp(self):
        output = ROOT / 'build/validation'
        output.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='detached-launch-', dir=output)
        self.root = Path(self.temp.name)
        (self.root / 'local-test.json').write_text('{}')
        self.request = dict(root=str(self.root), exe=str(self.root / 'Game/game.exe'),
                            working=str(self.root / 'Game'), arguments=['--root', 'path with spaces'],
                            profile=str(self.root / 'Profile'), output=str(self.root / 'logs/out.txt'),
                            error=str(self.root / 'logs/err.txt'))

    def tearDown(self):
        self.temp.cleanup()

    def test_redirects_real_files_and_isolates_environment(self):
        parent = dict(os.environ)
        def spawn(arguments, **options):
            self.assertEqual(arguments, [self.request['exe'], '--root', 'path with spaces'])
            self.assertEqual(options['cwd'], self.root / 'Game')
            self.assertEqual(options['stdin'], module.subprocess.DEVNULL)
            self.assertTrue(isinstance(options['stdout'], io.IOBase))
            self.assertTrue(isinstance(options['stderr'], io.IOBase))
            self.assertEqual(options['env']['USERPROFILE'], str(self.root / 'Profile'))
            self.assertEqual(options['env']['LOCALAPPDATA'], str(self.root / 'Profile/AppData/Local'))
            options['stdout'].write(b'child output')
            options['stderr'].write(b'child error')
            return type('Process', (), {'pid': 123})()
        with patch.object(module.subprocess, 'Popen', side_effect=spawn):
            self.assertEqual(module.launch(self.request), 123)
        self.assertEqual(Path(self.request['output']).read_bytes(), b'child output')
        self.assertEqual(Path(self.request['error']).read_bytes(), b'child error')
        self.assertEqual(dict(os.environ), parent)

    def test_refuses_outside_executable_before_launch(self):
        self.request['exe'] = str(self.root / '../foreign.exe')
        with patch.object(module.subprocess, 'Popen') as spawn:
            with self.assertRaises(ValueError): module.launch(self.request)
            spawn.assert_not_called()

    def test_refuses_outside_profile(self):
        self.request['profile'] = str(self.root / '../profile')
        with patch.object(module.subprocess, 'Popen') as spawn:
            with self.assertRaises(ValueError): module.launch(self.request)
            spawn.assert_not_called()

    def test_refuses_outside_log(self):
        self.request['error'] = str(self.root / '../error.txt')
        with patch.object(module.subprocess, 'Popen') as spawn:
            with self.assertRaises(ValueError): module.launch(self.request)
            spawn.assert_not_called()

    def test_refuses_existing_output(self):
        output = Path(self.request['output'])
        output.parent.mkdir()
        output.write_bytes(b'keep evidence')
        with patch.object(module.subprocess, 'Popen') as spawn:
            with self.assertRaises(FileExistsError): module.launch(self.request)
            spawn.assert_not_called()
        self.assertEqual(output.read_bytes(), b'keep evidence')

    def test_refuses_environment_without_marker(self):
        (self.root / 'local-test.json').unlink()
        with patch.object(module.subprocess, 'Popen') as spawn:
            with self.assertRaises(ValueError): module.launch(self.request)
            spawn.assert_not_called()


if __name__ == '__main__':
    unittest.main()
