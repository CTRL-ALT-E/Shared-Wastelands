"""Exercise production load completion and lease cleanup without Kenshi.
Run after deps/env.ps1; --baseline compiles b0326ba's wrapper (expected failure).
No game, networking, or save files are opened. Temporary fixture files stay in build/validation.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def function(source, signature):
    start = source.index(signature + '\n{')
    return source[start:source.index('\n}', start) + 2]

def main():
    source = (ROOT / 'src/coop-plugin/store.cpp').read_text(encoding='utf-8')
    load_source = source
    if '--baseline' in sys.argv:
        load_source = subprocess.check_output(['git', 'show', 'b0326ba:src/coop-plugin/store.cpp'],
            cwd=ROOT, encoding='utf-8')
    fixture = r'''
#include <stdio.h>
#include <string>
#include <vector>
#include <map>
#include "baseshow.h"
#include "areafresh.h"
int g_afSetPhase = 0, g_afSetRefetched = 0, g_afSetNewer = 0, g_afSetGen = -1, g_afSetGoWorld = -1;
int g_afWfOn = 0, g_afWf = 0, g_afWfDone = 0, g_afWfHeld = 0;
double g_afWfAskAt = 0;
std::vector<int> g_afSetKeys;
std::map<int, int> g_afSet;
std::map<int, double> g_afSetAskAt;
long long g_afSetLeaseCant = 0;
struct Answer { unsigned kind, why; int x,y; };
std::vector<Answer> answers;
std::string N(long long) { return "n"; }
std::string AfXy(int, int) { return "xy"; }
void DebugLog(const std::string&) {}
bool AfSend(unsigned kind, unsigned why, int x, int y, long long) {
    Answer a = {kind, why, x, y}; answers.push_back(a); return true;
}
CLEANUP
void AfSettleDrop(const char* why) { AfSettleDropHere(why); }
int loadResult = 0, prepares = 0, ends = 0;
namespace coop {
long StoreWorldGenNow() { return 10; }
void BuildDiscoveredLoadEnded(long) { ++ends; }
void ItemsBoxOwedLoadEnded(long) { ++ends; }
void OwnNewSqLoadEnded() { ++ends; }
}
void RaidLentLoadEnded(long) { ++ends; }
void OwnOverlayPrepare(const void*, const void*) { ++prepares; }
int orig_loadGameHook(void*, const void*, const void*) { return loadResult; }
LOAD
#define CHECK(x) do { if (!(x)) { printf("FAIL line %d: %s\n", __LINE__, #x); return 1; } } while(0)
void seed() {
    AfSettleReset(); answers.clear(); prepares = ends = 0;
    g_afSetPhase = 2; g_afSetGoWorld = 10;
    g_afSetKeys.push_back(areafresh::Key(1,2)); g_afSet[g_afSetKeys.back()] = areafresh::kSetLease;
    g_afSetKeys.push_back(areafresh::Key(2,3)); g_afSet[g_afSetKeys.back()] = areafresh::kSetLeaseRead;
    g_afSetKeys.push_back(areafresh::Key(3,4)); g_afSet[g_afSetKeys.back()] = areafresh::kSetFresh;
    g_afWfHeld = 1;
}
int main() {
    // A normal engine failure and its silent-return case both fail to start this world.
    const int failures[] = {1, 2, -1};
    for (int i=0; i<3; ++i) {
        seed(); loadResult = failures[i];
        CHECK(LoadGamePrepared(0,0,0) == failures[i]);
        CHECK(prepares == 1 && ends == 4);
        CHECK(g_afSetPhase == 0 && g_afSetKeys.empty() && g_afWfHeld == 0);
        CHECK(answers.size() == 3);
        CHECK(answers[0].kind == areafresh::kCant && answers[0].why == areafresh::kWhyNotLoaded && answers[0].x == 1 && answers[0].y == 2);
        CHECK(answers[1].kind == areafresh::kCant && answers[1].why == areafresh::kWhyNotLoaded && answers[1].x == 2 && answers[1].y == 3);
        CHECK(answers[2].kind == areafresh::kCant && answers[2].why == areafresh::kWhyWorldFirst);
        // Cleanup is idempotent, and the same connection can seed a fresh retry.
        AfSettleDrop("repeat cleanup"); CHECK(answers.size() == 3);
    }
    seed(); loadResult = 0;
    CHECK(LoadGamePrepared(0,0,0) == 0);
    CHECK(prepares == 1 && ends == 4);
    CHECK(g_afSetPhase == 2 && answers.empty() && g_afWfHeld == 1);
    // No settle: failed ordinary load must neither emit messages nor invent state.
    AfSettleReset(); answers.clear(); loadResult = 1;
    CHECK(LoadGamePrepared(0,0,0) == 1 && answers.empty() && g_afSetPhase == 0);
    puts("PASS production load wrapper: failed/silent/negative results release only held leases; retry, idempotence, successful load and no-settle controls");
    return 0;
}
'''
    cleanup = '\n'.join(function(source, signature) for signature in [
        'void AfSettleLeaseCant(int k, const char* why)', 'void AfSettleReset()',
        'void AfSettleDropHere(const char* why)'])
    fixture = fixture.replace('CLEANUP', cleanup).replace('LOAD\n',
        function(load_source, 'int LoadGamePrepared(void* self, const void* folder, const void* name)') + '\n')
    output = ROOT / 'build/validation'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='load-cleanup-', dir=output) as temp:
        folder = Path(temp)
        (folder / 'fixture.cpp').write_text(fixture, encoding='utf-8')
        (folder / 'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp /Fefixture.exe\n', encoding='ascii')
        subprocess.run(['cmd', '/d', '/c', 'compile.bat'], cwd=folder,
            env=dict(os.environ, SW_TEST_REPO=str(ROOT)), check=True)
        subprocess.run([str(folder / 'fixture.exe')], cwd=folder, check=True)

if __name__ == '__main__':
    main()
