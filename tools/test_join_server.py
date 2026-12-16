"""Run from the repo after a Windows server build. Only uses fresh disposable worlds."""
from pathlib import Path
import os
import re
import argparse

import socket
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SERVER = SRC / "coop-store" / "SharedWastelandsServer.exe"


def version(path, key):
    return re.search(r"\b" + key + r"\s*=\s*(\d+);", path.read_text(encoding="utf8")).group(1)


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
    subprocess.run(cmd, cwd=build, shell=True, check=True)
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
            check = (f"$ErrorActionPreference='Stop'; $udp=@(Get-NetUDPEndpoint -OwningProcess {proc.pid}); "
                     f"if ($udp.Count -ne 1 -or $udp[0].LocalPort -ne {port} -or "
                     "$udp[0].LocalAddress -ne '127.0.0.1') {throw 'Non-local or missing test socket'}; "
                     "$udp | Select-Object OwningProcess,LocalAddress,LocalPort")
            subprocess.run(["pwsh", "-NoProfile", "-Command", check], check=True, timeout=20)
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
    binary = build_probe()
    scenario(binary, False, server)
    scenario(binary, True, server)
