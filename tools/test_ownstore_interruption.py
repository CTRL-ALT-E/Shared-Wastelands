"""Run real Win32 ownstore commit/reopen and exact production restore-read checks, with disposable files only."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload",type=Path,help="Optional disposable squad bytes for exact replay conservation")
    args=parser.parse_args()
    source=(ROOT/'src/coop-plugin/store.cpp').read_text(encoding='utf-8')
    start=source.index('    bool ok = ReadFileBytes(',source.index('int OwnBuildReadRecord('))
    read=source[start:source.index('\n    if (!ok) {',start)]
    fixture=(ROOT/'tools/ownstore_interruption_regression.cpp').read_text().replace('RESTORE_READ',read)
    output=ROOT/'build/validation'; output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ownstore-interrupt-',dir=output) as temp:
        folder=Path(temp); (folder/'data').mkdir()
        # Include the production source by absolute path so the generated fixture has no copied implementation.
        fixture=fixture.replace('../src/coop-plugin/ownstore.cpp',str(ROOT/'src/coop-plugin/ownstore.cpp').replace('\\','/'))
        (folder/'fixture.cpp').write_text(fixture)
        (folder/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp "%SW_TEST_REPO%\\src\\common\\storemeta.cpp" "%SW_TEST_REPO%\\src\\common\\fileprobe.cpp" "%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Fefixture.exe /link shell32.lib\n',encoding='ascii')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=folder,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        subprocess.run([str(folder/'fixture.exe'),str(folder/'data')]+([str(args.payload.resolve())] if args.payload else []),cwd=folder,check=True)
if __name__=='__main__': main()
