import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_friend_build import LOADER, REQUIRED


class FriendBuildTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name) / "test game"
        self.mod = self.game / "mods" / "Shared Wastelands"
        self.mod.mkdir(parents=True)
        self.manifest = Path(tmp.name) / "PACKAGE-MANIFEST.txt"
        rows = []
        for name in sorted(REQUIRED):
            data = name.encode()
            (self.mod / name).write_bytes(data)
            rows.append(f"{hashlib.sha256(data).hexdigest()}\t{len(data)}\t{name}\tsrc")
        (self.game / LOADER).write_bytes((self.mod / LOADER).read_bytes())
        self.manifest.write_text(f"files: {len(rows)}\n# sha256<TAB>bytes<TAB>path<TAB>source\n" + "\n".join(rows))

    def check(self, *extra):
        return subprocess.run([sys.executable, Path(__file__).with_name("check_friend_build.py"),
                               self.game, self.manifest, *extra], capture_output=True, text=True)

    def test_peer_match(self):
        identity = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        result = self.check("--peer", identity)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(identity, result.stdout)
        self.assertIn("IDs match", result.stdout)

    def test_peer_mismatch(self):
        result = self.check("--peer", "0" * 64)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Peer package ID differs", result.stderr)

    def test_changed_file(self):
        for path in [self.mod / "SharedWastelands.dll", self.game / LOADER]:
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(b"x" * len(original))
                result = self.check()
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(path), result.stderr)
                path.write_bytes(original)

    def test_missing_manifest(self):
        self.manifest.unlink()
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Missing manifest", result.stderr)


if __name__ == "__main__":
    unittest.main()
