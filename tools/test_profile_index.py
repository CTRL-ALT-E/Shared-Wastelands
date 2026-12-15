"""S02 production identity/index recognition with disposable Windows files only.
Loads full ownstore.cpp and extracts unchanged reader/verdict functions from store.cpp.
"""
import os
from pathlib import Path
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]
def function(source,start):
    at=source.index(start)
    return source[at:source.index('\n}',at)+2]
def main():
    source=(ROOT/'src/coop-plugin/store.cpp').read_text(encoding='utf-8')
    fixture=(ROOT/'tools/profile_index_regression.cpp').read_text()
    fixture=fixture.replace('PRODUCTION_READ_INDEX',function(source,'bool OwnReadIndexLines('))
    fixture=fixture.replace('PRODUCTION_INDEX_VERDICT',function(source,'int OwnStoreIndexVerdict('))
    fixture=fixture.replace('../src/coop-plugin/ownstore.cpp',str(ROOT/'src/coop-plugin/ownstore.cpp').replace('\\','/'))
    output=ROOT/'build/validation'; output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='profile-index-',dir=output) as name:
        temp=Path(name); (temp/'data').mkdir()
        (temp/'fixture.cpp').write_text(fixture,encoding='utf-8')
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp "%SW_TEST_REPO%\\src\\common\\storemeta.cpp" "%SW_TEST_REPO%\\src\\common\\fileprobe.cpp" "%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Fefixture.exe /link shell32.lib\n',encoding='ascii')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        subprocess.run([str(temp/'fixture.exe'),str(temp/'data')],cwd=temp,check=True)
if __name__=='__main__': main()
