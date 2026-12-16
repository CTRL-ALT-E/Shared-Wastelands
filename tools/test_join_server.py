"""Run from the repo after a Windows server build. Only uses fresh disposable worlds."""
from pathlib import Path
import os
import re
import argparse
import ctypes
import hashlib
import struct
import socket
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SERVER = SRC / "coop-store" / "SharedWastelandsServer.exe"


def version(path, key):
    return re.search(r"\b" + key + r"\s*=\s*(\d+);", path.read_text(encoding="utf8")).group(1)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probe_key(args, enet):
    # The probe is independent of the server. Never cache a test result or a world.
    digest = hashlib.sha256(subprocess.list2cmdline(args).encode())
    files = [Path(__file__), ROOT / "tools/vc2010-env.bat", ROOT / "tools/join_probe.cpp"]
    files.extend(sorted((SRC / "common").rglob("*.h")))
    files.extend(sorted(enet.rglob("*.h")))
    files.extend(sorted(enet.glob("*.c")))
    for name in ("VC2010", "COOP_SDK", "CL", "_CL_", "LINK", "_LINK_"):
        digest.update(repr((name, os.getenv(name))).encode())
    if os.getenv("VC2010"):
        tools = Path(os.environ["VC2010"]) / "VC/bin/amd64"
        files.extend([tools / "cl.exe", tools / "link.exe"])
    if os.getenv("COOP_SDK"):
        sdk = Path(os.environ["COOP_SDK"])
        files.extend([sdk / "Include/Windows.h", sdk / "Lib/x64/ws2_32.lib", sdk / "Lib/x64/winmm.lib"])
    for path in files:
        digest.update(str(path).encode() + b"\0" + sha(path).encode())
    return digest.hexdigest()


def verify_socket(pid, port):
    # Windows UDP_TABLE_OWNER_PID. Each row ends in a port DWORD and PID.
    endpoints = []
    for family, width in ((socket.AF_INET, 12), (socket.AF_INET6, 28)):
        size = ctypes.c_ulong(0)
        for _ in range(4):
            buf = ctypes.create_string_buffer(size.value)
            rc = ctypes.windll.iphlpapi.GetExtendedUdpTable(
                buf if size.value else None, ctypes.byref(size), False, family, 1, 0)
            if rc == 0:
                break
            if rc != 122:  # ERROR_INSUFFICIENT_BUFFER
                raise ctypes.WinError(rc)
        else:
            raise RuntimeError("UDP table kept changing")
        count, = struct.unpack_from("<I", buf)
        for offset in range(4, 4 + count * width, width):
            owner, = struct.unpack_from("<I", buf, offset + width - 4)
            if owner == pid:
                addr = socket.inet_ntop(family, buf[offset:offset + (4 if width == 12 else 16)])
                endpoints.append((addr, struct.unpack_from("!H", buf, offset + width - 8)[0]))
    if endpoints != [("127.0.0.1", int(port))]:
        raise RuntimeError(f"Unexpected UDP endpoints for {pid}: {endpoints}")
    print(f"PASS PID {pid} loopback only: {endpoints}", flush=True)


def build_probe():
    enet = SRC / "coop-plugin" / "third_party" / "enet"
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    probe = build / "join_probe.exe"
    args = ["cl", "/nologo", "/MD", "/EHsc", "/TP", "/DWINVER=0x0501", "/D_WIN32_WINNT=0x0501",
            "/I", SRC / "common", "/I", enet / "include", ROOT / "tools" / "join_probe.cpp"]
    args.extend(enet / (name + ".c") for name in "callbacks compress host list packet peer protocol win32".split())
    args.extend(["/Fejoin_probe.exe", "/link", "winmm.lib", "ws2_32.lib"])
    cmd = 'call "' + str(ROOT / "tools" / "vc2010-env.bat") + '" && ' + subprocess.list2cmdline(args)
    stamp = build / "join_probe.sha256"
    key = probe_key(args, enet)
    if (os.getenv("VC2010") and os.getenv("COOP_SDK") and probe.is_file() and
            stamp.is_file() and stamp.read_bytes() == (key + " " + sha(probe)).encode()):
        print("Verified cached probe", key[:12])
        return probe
    print("Building probe", key[:12])
    subprocess.run(cmd, cwd=build, shell=True, check=True, timeout=120)
    stamp.write_bytes((key + " " + sha(probe)).encode())
    return probe


def scenario(probe, accepted, exe):
    policy = "Accepted" if accepted else "Rejected"
    root = Path(tempfile.mkdtemp(dir=ROOT / "build", prefix="join-" + policy + "-"))
    print(policy, root, flush=True)
    world = root / "Trial"
    world.mkdir()
    (world / "rules.txt").write_text("DIFFERENT MODS = " + policy + "\n")
    (world / "mods.txt").write_text("known=1\nhash=1111111111111111\na=Sand.mod|1|11111111\na=Rock.mod|2|22222222\n")
    # Keep the executable path stable. Only the disposable data moves.
    if exe != SERVER and exe.read_bytes() != SERVER.read_bytes():
        raise RuntimeError("Staged test server differs from this build")
    if b"--loopback-only\0" not in exe.read_bytes():
        raise RuntimeError("Rebuild the server with loopback support before testing")
    env = os.environ.copy()
    for key in ("USERPROFILE", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP"):
        env[key] = str(root)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    store = version(SERVER.with_name("store_main.cpp"), "kProtocol")
    live = version(SRC / "coop-plugin" / "net" / "session.cpp", "kProtocolVersion")
    with (root / "server.log").open("wb") as log:
        proc = subprocess.Popen([exe, "--dir", world, "--keep-running", "--no-router", "--loopback-only", "--port", port],
                                cwd=root, env=env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            ready = world / "shared-wastelands-server.log"
            deadline = time.monotonic() + 10
            while not (ready.exists() and b" listening" in ready.read_bytes()):
                if proc.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Server not ready: " + str(root))
                time.sleep(0.05)
            verify_socket(proc.pid, port)
            subprocess.run([probe, port, store, live, str(int(accepted))], cwd=root, env=env,
                           timeout=45, check=True)
        finally:
            try:
                proc.communicate(b"stop\n", timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
        if proc.returncode:
            raise RuntimeError("Server exit code " + str(proc.returncode))
    rows = [line.split("\t") for line in (world / "profiles.txt").read_text().splitlines()]
    slots = [line.split("\t") for line in (world / "slots.txt").read_text().splitlines()]
    expected = {("a" * 32, "0"), ("b" * 32, "1")}
    if (len(rows) != 2 or len(slots) != 2 or {(r[1], r[3]) for r in rows} != expected
            or {(s[1], s[2]) for s in slots} != expected
            or any(r[2] != "1" or r[6] != "active" or (not accepted and r[9] != "played") for r in rows)):
        raise RuntimeError("Unexpected profiles or slots on disk: " + str(world))
    print("PASS clean server stop", policy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--staged-server", type=Path, default=SERVER)
    server = parser.parse_args().staged_server.resolve()
    if sha(server) != sha(SERVER) or b"--loopback-only\0" not in server.read_bytes():
        raise RuntimeError("Missing loopback support or different staged server")
    print("Server SHA-256", sha(server))
    start = time.perf_counter()
    binary = build_probe()
    ready = time.perf_counter()
    print(f"Probe setup: {ready-start:.3f}s")
    scenario(binary, False, server)
    scenario(binary, True, server)
    print(f"Two worlds: {time.perf_counter()-ready:.3f}s; total: {time.perf_counter()-start:.3f}s")
