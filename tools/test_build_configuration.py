"""Check that configurable reference paths preserve the signature-proof refusal gate."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SignatureInputs(unittest.TestCase):
    def test_missing_configured_inputs_never_produce_a_pass_stamp(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            env = dict(os.environ, COOP_EXE_1065=str(base / 'steam-1065.exe'),
                       COOP_EXE_1068=str(base / 'steam-1068.exe'))
            stamp = base / 'signatures.proved'
            script = Path(__file__).with_name('prove_signatures.py')
            # Repeat to verify a refusal cannot become a cached success.
            for _ in range(2):
                result = subprocess.run([sys.executable, str(script), '--stamp', str(stamp)],
                                        env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(env['COOP_EXE_1065'], result.stdout)
                self.assertIn(env['COOP_EXE_1068'], result.stdout)
                self.assertIn('PROOF: FAIL', result.stdout)
                self.assertNotIn('PROOF: SKIPPED', result.stdout)
                self.assertFalse(stamp.exists())


@unittest.skipUnless(os.name == 'nt', 'Windows batch environment')
class ToolchainInputs(unittest.TestCase):
    def test_explicit_missing_paths_are_not_replaced_by_an_installed_toolchain(self):
        with tempfile.TemporaryDirectory(prefix='sw toolchain ') as folder:
            root = Path(folder)
            env = dict(os.environ, VC2010=str(root), COOP_SDK=str(root / 'sdk'))
            script = Path(__file__).with_name('vc2010-env.bat')
            result = subprocess.run(['cmd', '/d', '/c', str(script)], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('VS2010 x64 compiler missing', result.stdout)
            # A sentinel executable satisfies only the path check; it must never be run.
            compiler = root / 'VC/bin/amd64/cl.exe'
            compiler.parent.mkdir(parents=True)
            compiler.write_bytes(b'not an executable')
            result = subprocess.run(['cmd', '/d', '/c', str(script)], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('Windows SDK 7.1 headers missing', result.stdout)


if __name__ == '__main__':
    unittest.main()
