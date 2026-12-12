"""Compile the real client/server policy-call statements with v100.

--baseline deliberately fails against the committed pre-fix calls. No files are
recycled: the fixture supplies policy data and tests only the admission decision.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "bb8c368"


def statements(path, function, baseline):
    if baseline:
        source = subprocess.check_output(
            ["git", "-c", "safe.directory=" + str(ROOT), "show", BASELINE + ":" + path],
            cwd=ROOT, text=True, encoding="utf-8")
    else:
        source = (ROOT / path).read_text(encoding="utf-8")
    start = source.index("bool " + function + "(")
    end = source.index("\n}", start)
    body = source[start:end]
    start = body.index("    unsigned long nuke = 1, maxMb = 0;")
    end = body.index("return false;", start) + len("return false;")
    return body[start:end]


def main():
    if os.name != "nt":
        raise SystemExit("Windows and configured v100/SDK 7.1 required; no test was run")
    baseline = "--baseline" in sys.argv
    server = statements("src/coop-store/store_main.cpp", "RepairBinCanTake", baseline)
    client = statements("src/coop-plugin/ownstore.cpp", "CheckpointBinCanTake", baseline)
    code = r"""
#include <cstdio>
#include "restoreguard.h"
volatile unsigned long policyNuke=0,policyMaxMb=100;
volatile bool readable=true;
unsigned long long folderBytes=4096;
int reads=0;
// The real registry reader is not a trivial inline setter. Keep the same call
// boundary so v100 cannot optimize away the ordering error in the old expression.
__declspec(noinline) bool BinPolicyRead(const std::string&,unsigned long*n,unsigned long*m){
 ++reads;if(!readable)return false;*n=policyNuke;*m=policyMaxMb;return true;
}
unsigned long long CheckpointFolderBytes(const std::string&){return folderBytes;}
bool Server(){std::string root="fixture";unsigned long long bytes=folderBytes;
SERVER
return true;}
bool Client(){std::string root="fixture",dir="fixture";
CLIENT
return true;}
#define CHECK(x) do{if(!(x)){printf("FAIL line %d: %s\n",__LINE__,#x);return 1;}}while(0)
int main(){
 CHECK(Server());CHECK(Client());CHECK(reads==2);
 readable=false;CHECK(!Server());CHECK(!Client());
 readable=true;policyNuke=1;CHECK(!Server());CHECK(!Client());
 policyNuke=0;policyMaxMb=0;CHECK(!Server());CHECK(!Client());
 policyMaxMb=1;folderBytes=1ULL<<20;CHECK(Server());CHECK(Client());
 ++folderBytes;CHECK(!Server());CHECK(!Client());
 CHECK(!restoreguard::RecycleBinCanTake(false,true,1,1ULL<<40));
 CHECK(!restoreguard::RecycleBinCanTake(true,false,1,1ULL<<40));
 CHECK(!restoreguard::RecycleBinCanTake(true,true,1,0));
 CHECK(!restoreguard::RecycleBinCanTake(true,true,(1ULL<<30)+1,1ULL<<40));
 puts("PASS: production client/server policy calls allow eligible backups; unreadable policy, immediate-delete, capacity and drive/bin refusals remain");
}
""".replace("SERVER", server).replace("CLIENT", client)
    output = ROOT / "build" / "validation"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="backup-policy-", dir=output) as name:
        folder = Path(name)
        (folder / "fixture.cpp").write_text(code, encoding="utf-8")
        (folder / "compile.bat").write_text(
            '@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 2\n'
            'cl /nologo /EHsc /O2 /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp /Fefixture.exe\n',
            encoding="ascii")
        subprocess.run(["cmd", "/d", "/c", "compile.bat"], cwd=folder,
                       env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True)
        subprocess.run([str(folder / "fixture.exe")], cwd=folder, check=True)


if __name__ == "__main__":
    main()
