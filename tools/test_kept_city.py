"""Run against the server with a new synthetic world only. Build test_kept_city.cpp first."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
build = root / "build"
server = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "src/coop-store/SharedWastelandsServer.exe"
pieces, towns = subprocess.check_output([build / "test_kept_city.exe", "--fixture"], text=True).split("---\n")
with tempfile.TemporaryDirectory(dir=build) as tmp:
    folder = Path(tmp) / "City"
    folder.mkdir()
    (folder / "world.txt").write_bytes(b"v1\tCity\t1000000000\nid\t1000000000-12345678\tborn\n")
    (folder / "kept-pieces.txt").write_text(pieces)
    (folder / "kept-towns.txt").write_text(towns)
    for cycle in range(2):
        result = subprocess.run([server, "--root", tmp, "--dir", folder, "--reset-world", "--keep-buildings"],
                                cwd=tmp, capture_output=True, timeout=30)
        if result.returncode:
            raise RuntimeError((result.returncode, result.stdout[-1200:], result.stderr[-400:]))
        current = (folder / "kept-pieces.txt").read_text()
        if current != pieces:
            raise RuntimeError("City pieces, ownership or furniture link changed: " + current)
        changed = (folder / "kept-towns.txt").read_text()
        if "house" in changed or "chest" in changed:
            raise RuntimeError("City pieces reassigned to a player outpost: " + changed)
        if len(list(Path(tmp).glob("*/world.txt"))) != cycle + 2:
            raise RuntimeError("Missing pre-reset world")
        print("PASS reset", cycle + 1, "unchanged house and chest, no player outpost, original preserved")
