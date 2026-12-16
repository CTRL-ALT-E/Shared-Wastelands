"""Regression checks for the quick Windows loopback probe without launching a game."""
import os
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

import test_join_server as probe


class QuickProbe(unittest.TestCase):
    def test_cache_reuses_only_matching_inputs_and_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            enet = src / "coop-plugin/third_party/enet"
            files = [root / "tools/vc2010-env.bat", root / "tools/join_probe.cpp",
                     src / "common/storelink.h", enet / "host.c", enet / "include/enet/enet.h",
                     root / "VC/bin/amd64/cl.exe", root / "VC/bin/amd64/link.exe",
                     root / "Include/Windows.h", root / "Lib/x64/ws2_32.lib", root / "Lib/x64/winmm.lib"]
            for file in files:
                file.parent.mkdir(exist_ok=True, parents=True)
                file.write_bytes(b"original")
            exe = root / "build/join_probe.exe"

            def compile_probe(*args, **kwargs):
                exe.write_bytes(b"rebuilt")

            with patch.multiple(probe, ROOT=root, SRC=src), patch.dict(
                    os.environ, VC2010=tmp, COOP_SDK=tmp), patch.object(
                    probe.subprocess, "run", side_effect=compile_probe) as run:
                probe.build_probe()
                probe.build_probe()
                self.assertEqual(run.call_count, 1)
                for n, file in enumerate([exe, *files], 2):
                    file.write_bytes(b"modified")
                    probe.build_probe()
                    self.assertEqual(run.call_count, n, file.name)

    @unittest.skipUnless(os.name == "nt", "Windows socket table")
    def test_wrong_port_and_additional_socket_rejected(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            probe.verify_socket(os.getpid(), port)
            with self.assertRaises(RuntimeError):
                probe.verify_socket(os.getpid(), 0)
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as second:
                second.bind(("127.0.0.1", 0))
                with self.assertRaises(RuntimeError):
                    probe.verify_socket(os.getpid(), port)


if __name__ == "__main__":
    unittest.main()
