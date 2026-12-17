// Standalone I05 reproducer. Run with the v100 x64 environment from the repo root:
// cl /nologo /EHsc /MD tools\test_interrupted_box.cpp /Fobuild\ /Febuild\test_interrupted_box.exe
// The original 3360057 logic fails the last case. Exercise load evidence
// and the holder decision without simulating engine inventory mutation.
#include "../src/common/splitreturn.h"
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
    HandLine l = HandTestLine(kRoleSrc, 1, 17, 100);
    l.askerSlot = 1; l.holderSlot = 0; l.seqE = 17;
    std::string raw;
    if (!HandLineFormat(l, &raw)) return 1;
    std::vector<std::string> lines(1, raw);
    HandLine claim;
    if (!SplitClaim(lines, "handtest", 0, 0, 17, &claim) ||
        SplitClaim(lines, "handtest", 0, 1, 17, &claim) ||
        SplitClaim(lines, "handtest", 0, 0, 16, &claim) ||
        SplitClaim(lines, "different", 0, 0, 17, &claim)) return 1;
    lines.push_back(raw);
    if (SplitClaim(lines, "handtest", 0, 0, 17, &claim)) return 1;
    cooppar::ParityItem cf;
    cf.section = l.section; cf.baseSid = "plate"; cf.quantity = qty;
    std::vector<cooppar::ParityItem> saved(1, cf), applied(1, cf);
    saved[0].quantity = before - qty;
    applied[0].quantity = loaded;
    const bool receipt = SplitRestored(saved, applied, claim, cf);
    if (receipt != (before > qty && loaded == before)) return 1;
    applied[0].x++;
    if (SplitRestored(saved, applied, claim, cf)) return 1;
    applied[0].x--; applied[0].quality++;
    if (SplitRestored(saved, applied, claim, cf)) return 1;
    applied[0].quality--; applied[0].quantity += 2;
    if (SplitRestored(saved, applied, claim, cf)) return 1;
    int action = HolderAction(kStHeld, kVNot, 0, state, here);
    if (action == kActRebuild && receipt) action = kActCloseNoRebuild;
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
