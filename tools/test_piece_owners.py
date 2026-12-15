"""Exercise the production owner cache with synthetic reads; no engine or save access."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PRELUDE = r'''
#include "pieceowner.h"
#include "zonerec.h"
#include <cassert>
struct ZoneSwapEntry { long long writtenAt; unsigned long long seq; std::string file; };
struct AreaNamed { long long writtenAt; unsigned long long seq; std::vector<int> slots; };
std::map<std::string, AreaNamed> g_areaNamed;
int g_areaNamedGen, slot, reads;
bool valid;
namespace coop {
long BuildPieceRecordsGen() { return 7; }
int StoreSnapshotApplied() { return 1; }
enum { kAreaGateAreaRead };
int StoreAreaDoneXY(int, int, int, int) { return 1; }
int BuildPieceRecordOwner(const std::string&) { return -1; }
}
int MySlotForWire() { return slot; }
int PlayerFactionSidPod(char* out, int) { std::strcpy(out, "player"); return 1; }
bool ReadFileBytes(const std::string&, std::vector<char>* bytes) {
    ++reads;
    bytes->assign(valid ? 12 : 1, 0);
    (*bytes)[0] = zonekeep::kContainerVersion;
    return true;
}
#define ST_RATE(a,b) 0
void StSay(int, const std::string&) {}
std::string N(long long) { return ""; }
'''
CHECK = r'''
int main() {
    ZoneSwapEntry sw = {1, 2, "fixture"};
    const AreaPieceOwners* result = 0;
    assert(AreaPieceOwnersOf("zone.4.5", sw, 1, &result) && !result->complete);
    valid = true;
    assert(AreaPieceOwnersOf("zone.4.5", sw, 1, &result) && result->complete && reads == 2);
    assert(AreaPieceOwnersOf("zone.4.5", sw, 0, &result) && reads == 2);
    ++slot;
    assert(AreaPieceOwnersOf("zone.4.5", sw, 0, &result) && reads == 3);
}
'''


def main():
    source = (ROOT / "src/coop-plugin/store.cpp").read_text(encoding="utf-8")
    start = source.index("struct AreaPieceOwners {")
    end = source.index("\n}", source.index("int AreaPieceOwnersOf(", start)) + 2
    output = ROOT / "build" / "validation"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        tmp = Path(directory)
        cache = tmp / "cache.cpp"
        cache.write_text(PRELUDE + source[start:end] + CHECK)
        for fixture in [ROOT / "tools/piece_owner_regression.cpp", cache]:
            binary = tmp / fixture.stem
            if os.name == "nt":
                binary = binary.with_suffix(".exe")
                command = tmp / "compile.bat"
                command.write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
                    'cl /nologo /EHsc /O2 /MD /I"%SW_TEST_REPO%\\src\\common" "' + str(fixture) + '" /Fe' + binary.name + '\n', encoding="ascii")
                subprocess.run(["cmd", "/d", "/c", str(command)], cwd=tmp,
                    env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True)
            else:
                subprocess.run(["c++", "-std=c++03", "-I", str(ROOT / "src/common"),
                                str(fixture), "-o", str(binary)], check=True)
            subprocess.run([str(binary)], cwd=tmp, check=True)
    print("PASS: failed read retried, complete cache reused, changed local slot refreshed.")


if __name__ == "__main__":
    main()
