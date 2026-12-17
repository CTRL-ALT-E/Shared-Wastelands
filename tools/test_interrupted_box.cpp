// Standalone I05 reproducer. Run with the v100 x64 environment from the repo root:
// cl /nologo /EHsc /MD tools\test_interrupted_box.cpp /Fobuild\ /Febuild\test_interrupted_box.exe
// Expected to fail on 3360057. These are the no-live-object, no-RETURN-receipt
// decisions from HovLiveCopy and the holder verdict path, not an engine simulation.
#include "../src/common/handrec.h"
#include <cstdio>

static int check(const char* name, int before, int loaded, int guestAlreadyOwned)
{
    using namespace hovrec;
    // One unit split. No squad evidence for a box. Receiver never accepted it.
    const int qty = 1;
    const int state = HolderStateAfterLoad(0, 17, 0, 0, 1, 18);
    const int match = LineItemMatch(1, loaded, qty, 1, 1.0f, 1.0f, 1, 0, 0, 0);
    const int square = SquareLook(1, 1, loaded > 0, match);
    // All loaded, no other matching stack anywhere.
    const int here = HolderNotPlacedLook(1, square, 1, 0);
    const int action = HolderAction(kStHeld, kVNot, 0, state, here);
    const int after = loaded + (action == kActRebuild ? qty : 0);
    const bool ok = (action == kActRebuild || action == kActCloseNoRebuild)
                 && after == before;
    std::printf("%s %s: expected total %d, got %d (loaded %d, rebuild %d)\n",
        ok ? "PASS" : "FAIL", name, before + guestAlreadyOwned, after + guestAlreadyOwned,
        loaded, action == kActRebuild);
    return ok ? 0 : 1;
}

int main()
{
    int failures = check("whole unit restored", 1, 1, 3);
    failures += check("whole unit absent", 1, 0, 3);
    // Both split cases present an identical two-unit stack to the current lookup.
    // A blanket allowLarger change would fail the committed-debit case.
    failures += check("split debit stored", 3, 2, 1);
    failures += check("split debit NOT stored", 2, 2, 2);
    return failures ? 1 : 0;
}
