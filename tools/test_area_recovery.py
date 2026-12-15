"""Run the production format/selection fixture and, on Windows, the v100 file recovery tests."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    if os.name != "nt":
        with tempfile.TemporaryDirectory(prefix="area-format-") as name:
            binary = Path(name) / "format-test"
            subprocess.run(["c++", "-std=c++03", str(ROOT / "tools/area_format_regression.cpp"),
                            "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
        print("Windows file commit, rename and unlock scenarios require v100/SDK 7.1 and were skipped.")
        return
    output = ROOT / "build" / "validation"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="area-recovery-", dir=output) as name:
        folder = Path(name)
        (folder / "compile.bat").write_text(
            '@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /EHsc /O2 /MD "%SW_TEST_REPO%\\tools\\area_format_regression.cpp" /Feformat-test.exe || exit /b 1\n'
            'format-test.exe || exit /b 1\n'
            'cl /nologo /EHsc /O2 /MD "%SW_TEST_REPO%\\src\\coop-test\\audit_area_regression.cpp" '
            '"%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Fefixtures.exe /link shell32.lib\n',
            encoding="ascii")
        subprocess.run(["cmd", "/d", "/c", "compile.bat"], cwd=folder,
                       env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True)
        subprocess.run([str(folder / "fixtures.exe"), "zone.4.5"], cwd=folder, check=True)


if __name__ == "__main__":
    main()
