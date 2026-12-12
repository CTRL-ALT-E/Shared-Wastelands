"""Compile the Steam join and access-refresh functions with scripted inputs.

Set VC2010 and COOP_SDK as for the Windows build, then run this file with Python.
The fixture uses the production functions while substituting the UI, Steam and file reads.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def function(source, signature):
    """Extract one top-level function ending on its own unindented brace."""
    start = source.index(signature + "\n{")
    end = source.index("\n}", start)
    return source[start:end + 2]


def main():
    ui = (ROOT / "src/coop-plugin/ui.cpp").read_text(encoding="utf-8")
    server = (ROOT / "src/coop-store/store_main.cpp").read_text(encoding="utf-8")
    fixture = ROOT / "src/coop-test/join_access_fixture.cpp"
    functions = [
        function(ui, "static void PanelPushFriends(MyGUI::Gui* gui)"),
        function(ui, "static void PanelDropFriendPick(MyGUI::Gui* gui)"),
        function(ui, "static int PanelFriendPress()"),
        function(server, "bool AccessRefresh()"),
    ]
    with tempfile.TemporaryDirectory(prefix="sw-join-access-") as tmp:
        folder = Path(tmp)
        shutil.copyfile(fixture, folder / fixture.name)
        (folder / "join_access_under_test.inc").write_text("\n\n".join(functions), encoding="utf-8")
        (folder / "compile.bat").write_text(
            '@echo off\n'
            'call "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /we4715 /I"%SW_TEST_REPO%\\src\\common" '
            'join_access_fixture.cpp /Fejoin_access_fixture.exe\n',
            encoding="ascii",
        )
        subprocess.run(
            ["cmd.exe", "/d", "/c", "compile.bat"], cwd=folder,
            env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True,
        )
        subprocess.run([str(folder / "join_access_fixture.exe")], cwd=folder, check=True)


if __name__ == "__main__":
    main()
