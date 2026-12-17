"""Exercise the real server against temporary worlds with a damaged or busy previous reset."""
from pathlib import Path
import ctypes
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
build = root / "build"
server = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "src/coop-store/SharedWastelandsServer.exe"
pieces, towns = subprocess.check_output([build / "test_kept_city.exe", "--fixture"], text=True).split("---\n")
state = "kept-state\t3\nv3\t0\t0\t0\t0\t0\t0\t0\t0\t0\n"
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.restype = ctypes.c_void_p
kernel.CloseHandle.argtypes = [ctypes.c_void_p]


def check(name, fault):
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        folder = Path(tmp) / "City"
        folder.mkdir()
        world = b"v1\tCity\t1000000000\nid\t1000000000-12345678\tborn\n"
        (folder / "world.txt").write_bytes(world)
        (folder / "kept-pieces.txt").write_text(pieces)
        (folder / "kept-state.txt").write_text(state)
        (folder / "kept-towns.txt").write_text(towns)
        args = [server, "--root", tmp, "--dir", folder, "--reset-world", "--keep-buildings"]
        path = folder / name
        original = path.read_bytes()
        handle = None
        if fault == "locked":
            handle = kernel.CreateFileW(str(path), 0x80000000, 4, None, 3, 0, None)
            if handle == ctypes.c_void_p(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
        else:
            path.write_bytes(b"" if fault == "empty" else b"invalid header\n")
        try:
            result = subprocess.run(args, cwd=tmp, capture_output=True, timeout=30)
        finally:
            if handle:
                kernel.CloseHandle(handle)
        if result.returncode != 6 or (folder / "world.txt").read_bytes() != world or len(list(Path(tmp).glob("*/world.txt"))) != 1:
            print("FAIL", name, fault, "exit", result.returncode, "active house", b"house" in (folder / "kept-pieces.txt").read_bytes())
            return False
        if not handle:
            path.write_bytes(original)
        subprocess.run(args, cwd=tmp, capture_output=True, timeout=30, check=True)
        if (folder / "kept-pieces.txt").read_text() != pieces or (folder / "world.txt").read_bytes() == world:
            return False
        print("PASS", name, fault, "refused and retried")
        return True


def control(mode):
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        folder = Path(tmp) / "City"
        folder.mkdir()
        (folder / "world.txt").write_bytes(b"v1\tCity\t1000000000\nid\t1000000000-12345678\tborn\n")
        args = [server, "--root", tmp, "--dir", folder, "--reset-world"]
        if mode == "no-keep":
            (folder / "kept-pieces.txt").write_bytes(b"invalid")
        else:
            args.append("--keep-buildings")
        if mode == "complete":
            (folder / "kept-pieces.txt").write_text(pieces)
            (folder / "kept-towns.txt").write_text(towns)
            done = "kept-state\t3\n" + "".join(f"v3\t{i}\t1\t1\t1\t0\t0\t0\t0\t0\n" for i in range(2))
            (folder / "kept-state.txt").write_text(done)
        subprocess.run(args, cwd=tmp, capture_output=True, timeout=30, check=True)
        active = folder / "kept-pieces.txt"
        if active.exists() and b"house" in active.read_bytes():
            raise RuntimeError("Unexpected replay of completed rows")
        print("PASS control", mode)


for mode in ("no-keep", "first-reset", "complete"):
    control(mode)
results = [check(n, f) for n in ("kept-pieces.txt", "kept-state.txt") for f in ("locked", "empty", "invalid")]
sys.exit(0 if all(results) else 1)
