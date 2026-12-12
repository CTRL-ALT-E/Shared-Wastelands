"""Run real Windows area commit/recovery fault scenarios with the required v100 compiler."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    if os.name != "nt":
        raise SystemExit("Windows and configured v100/SDK 7.1 are required; no test was run")
    output = ROOT / "build" / "validation"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="area-recovery-", dir=output) as name:
        folder = Path(name)
        (folder / "compile.bat").write_text(
            '@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /EHsc /O2 /MD "%SW_TEST_REPO%\\src\\coop-test\\audit_area_regression.cpp" '
            '"%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Fefixtures.exe /link shell32.lib\n',
            encoding="ascii")
        subprocess.run(["cmd", "/d", "/c", "compile.bat"], cwd=folder,
                       env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True)
        subprocess.run([str(folder / "fixtures.exe"), "zone.4.5"], cwd=folder, check=True)


if __name__ == "__main__":
    main()
