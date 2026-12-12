"""Compile the production wake decision and active-lease scope with scripted engine reads.
Run after loading deps/env.ps1: python tools/test_store_faults.py [--baseline-wake]
--baseline-wake tests the committed pre-fix wake block against the new assertions.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = (ROOT / 'src/coop-plugin/store.cpp').read_text(encoding='utf-8')
    wake_source = source
    if '--baseline-wake' in sys.argv:
        wake_source = subprocess.check_output(['git', '-c', 'safe.directory=' + str(ROOT),
            'show', 'f2bf94c:src/coop-plugin/store.cpp'], cwd=ROOT, text=True, encoding='utf-8')
    begin = wake_source.index('const long long local =', wake_source.index('void detour_activate(void* platoon)'))
    # The target block follows the record's local stamp, not earlier wake guards.
    begin = wake_source.index('Pod q; const int ', wake_source.index('const long long local =', begin))
    end = wake_source.index(';', wake_source.index('const int road = coopsquad::WakeLoadRoad', begin)) + 1
    wake = wake_source[begin:end]
    start = source.index('int AfLeaseWriteActiveAt(const std::string& zoneId)\n{')
    lease = source[start:source.index('\n}', start) + 2]
    scope_start = source.index('struct AfLeaseWriteScope\n{')
    scope = source[scope_start:source.index('\n};', scope_start) + 3]
    fixture = r'''
#include <stdio.h>
#include <string>
#include "squadwriter.h"
#include "writerladder.h"
#include "areafresh.h"
#include "zonerec.h"
struct Pod { void* unloadedContainer; void* unloaded; int unloadedRead; };
static Pod input;
static int readable = 1, count = 0, g_wakeFilledUnread = 0;
int ReadPod(void*, Pod* p) { *p = input; return readable; }
int Plaus(void* p) { return p != 0; }
int CharRecCountPod(void*) { return count; }
namespace coop { bool IsContextPlatoon(void*) { return false; } }
int decide() {
    void* platoon = 0;
    struct { long long writtenAt; int gone; } r = {2, 0};
    long long local = 1;
    int npcHeldElsewhere = 0;
    WAKE_BLOCK
    return road;
}
int g_afLeaseWriting = 0, g_afLeaseWriteKey = -1;
LEASE_SCOPE
LEASE_FUNCTION
#define CHECK(x) do { if (!(x)) { printf("FAIL line %d: %s\n", __LINE__, #x); return 1; } } while (0)
int main() {
    input.unloaded = 0; input.unloadedContainer = 0; input.unloadedRead = -1;
    CHECK(decide() == coopsquad::kWakeRoadSwap);
    input.unloaded = (void*)1; input.unloadedRead = 0;
    CHECK(decide() == coopsquad::kWakeRoadSwap);
    input.unloadedContainer = (void*)1; input.unloadedRead = 1;
    CHECK(decide() == coopsquad::kWakeRoadLoad);
    input.unloadedRead = 0; count = 2;
    CHECK(decide() == coopsquad::kWakeRoadLoad); // already filled: don't append engine data again
    readable = 0;
    CHECK(decide() == coopsquad::kWakeRoadLoad); // real read failure retains the guarded error path
    CHECK(AfLeaseWriteActiveAt("zone.20.32") == 0);
    g_afLeaseWriting = 1; g_afLeaseWriteKey = areafresh::Key(20,32);
    CHECK(AfLeaseWriteActiveAt("zone.20.32") == 1);
    CHECK(AfLeaseWriteActiveAt("zone.21.32") == 0);
    CHECK(AfLeaseWriteActiveAt("not-a-zone") == 0);
    g_afLeaseWriteKey = -1;
    CHECK(AfLeaseWriteActiveAt("zone.20.32") == 0);
    g_afLeaseWriteKey = areafresh::Key(20,32); g_afLeaseWriting = 0;
    CHECK(AfLeaseWriteActiveAt("zone.20.32") == 0);
    try { AfLeaseWriteScope scope(areafresh::Key(20,32),1);
        CHECK(AfLeaseWriteActiveAt("zone.20.32") == 1); throw 1; } catch (...) {}
    CHECK(g_afLeaseWriting == 0 && g_afLeaseWriteKey == areafresh::Key(20,32));
    int path=-1, rung=-1;
    CHECK(coopwriter::ZoneWriterDecide(0,-1,-1,1,-1,0,0,0,60000,&path,&rung,0,1,1) == coopwriter::kWrMine);
    CHECK(path == coopwriter::kZonePathLease && rung == coopwriter::kRungNone);
    CHECK(coopwriter::ZoneWriterDecide(0,-1,-1,1,-1,0,0,0,60000,&path,&rung,0,1,0) == coopwriter::kWrRefuse);
    CHECK(coopwriter::ZoneWriterDecide(0,1,0,1,1,0,0,0,60000,&path,&rung) == coopwriter::kWrHeld);
    puts("PASS production wake wiring, exact active-lease scope and area writer decision");
    return 0;
}
'''.replace('WAKE_BLOCK', wake).replace('LEASE_FUNCTION', lease).replace('LEASE_SCOPE', scope)
    with tempfile.TemporaryDirectory(prefix='sw-store-faults-') as temp:
        folder = Path(temp)
        (folder / 'fixture.cpp').write_text(fixture, encoding='utf-8')
        (folder / 'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp "%SW_TEST_REPO%\\src\\common\\writerladder.cpp" /Fefixture.exe\n', encoding='ascii')
        subprocess.run(['cmd', '/d', '/c', 'compile.bat'], cwd=folder,
            env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True)
        subprocess.run([str(folder / 'fixture.exe')], cwd=folder, check=True)

if __name__ == '__main__':
    main()
