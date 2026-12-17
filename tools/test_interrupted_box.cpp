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
    std::vector<HandLine> claims, proven;
    std::vector<HandLine> invalid;
    if (!SplitClaims(lines, "handtest", 0, 0, 17, 64, &claims) ||
        SplitClaims(lines, "handtest", 0, 1, 17, 64, &invalid) ||
        SplitClaims(lines, "handtest", 0, 0, 16, 64, &invalid) ||
        SplitClaims(lines, "different", 0, 0, 17, 64, &invalid)) return 1;
    lines.push_back(raw);
    if (SplitClaims(lines, "handtest", 0, 0, 17, 64, &claims)) return 1;
    cooppar::ParityItem cf;
    cf.section = l.section; cf.baseSid = "plate"; cf.quantity = qty;
    std::vector<cooppar::ParityItem> saved(1, cf), applied(1, cf);
    saved[0].quantity = before - qty;
    applied[0].quantity = loaded;
    const bool receipt = SplitRestored(saved, applied, claims, std::vector<cooppar::ParityItem>(1, cf), &proven);
    if (receipt != (before > qty && loaded == before)) return 1;
    applied[0].x++;
    if (SplitRestored(saved, applied, claims, std::vector<cooppar::ParityItem>(1, cf), &proven)) return 1;
    applied[0].x--; applied[0].quality++;
    if (SplitRestored(saved, applied, claims, std::vector<cooppar::ParityItem>(1, cf), &proven)) return 1;
    applied[0].quality--; applied[0].quantity += 2;
    if (SplitRestored(saved, applied, claims, std::vector<cooppar::ParityItem>(1, cf), &proven)) return 1;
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

// Two different stacks, one unit held from each at the same save boundary.
static int paired(int restoredMask)
{
    using namespace hovrec;
    typedef cooppar::ParityItem Item;
    std::vector<Item> pending(2), saved(2), applied(2);
    std::vector<std::string> lines;
    for (int i = 0; i < 2; ++i)
    {
        HandLine l = HandTestLine(kRoleSrc, 1, 17 + i, 100);
        l.askerSlot = 1; l.holderSlot = 0; l.seqE = 17 + i; l.x = i;
        std::string raw;
        if (!HandLineFormat(l, &raw)) return 1;
        lines.push_back(raw);
        pending[i].section = l.section; pending[i].x = i;
        pending[i].baseSid = i ? "bread" : "plate";
        pending[i].quantity = 1;
        saved[i] = applied[i] = pending[i];
        saved[i].quantity = 2;
        applied[i].quantity = (restoredMask & (1 << i)) ? 3 : 2;
    }
    std::vector<HandLine> claims, proven;
    int receipts = 0;
    if (!SplitClaims(lines, "handtest", 0, 0, 18, 64, &claims) || claims.size() != 2) return 1;
    if (SplitRestored(saved, applied, claims, pending, &proven))
        for (size_t i = 0; i < proven.size(); ++i) receipts |= 1 << proven[i].x;
    if (receipts != restoredMask) return 1;
    std::vector<HandLine> rejected;
    if (SplitClaims(lines, "handtest", 0, 0, 18, 1, &rejected) ||
        SplitClaims(lines, "handtest", 0, 0, 17, 64, &rejected)) return 1;
    HandLine conflict = claims[1];
    conflict.x = claims[0].x;
    if (!HandLineFormat(conflict, &lines[1]) || SplitClaims(lines, "handtest", 0, 0, 18, 64, &rejected)) return 1;
    conflict = claims[1]; conflict.reqId = claims[0].reqId;
    if (!HandLineFormat(conflict, &lines[1]) || SplitClaims(lines, "handtest", 0, 0, 18, 64, &rejected)) return 1;
    std::vector<Item> extra = saved, changed = applied;
    Item third = saved[0]; third.x = 2;
    extra.push_back(third); third.quantity++; changed.push_back(third);
    if (SplitRestored(extra, changed, claims, pending, &rejected)) return 1;
    int failures = 0;
    for (int i = 0; i < 2; ++i)
    {
        int qty = applied[i].quantity;
        const int match = LineItemMatch(1, qty, 1, 1, 0, 0, 1, 0, 0, 0);
        const int here = HolderNotPlacedLook(1, SquareLook(1, 1, 1, match), 1, 0);
        const int state = HolderStateAfterLoad(0, 17 + i, 0, 0, 1, 18);
        if (HolderAction(kStHeld, kVNot, 0, state, here) == kActRebuild && !(receipts & (1 << i))) ++qty;
        if (qty != 3) ++failures;
        std::printf("%s pair mask %d %s: expected 3, got %d\n", qty == 3 ? "PASS" : "FAIL",
                    restoredMask, pending[i].baseSid.c_str(), qty);
    }
    return failures;
}

int main()
{
    int failures = check("whole unit restored", 1, 1, 3);
    failures += check("whole unit absent", 1, 0, 3);
    // Both split cases present an identical two-unit stack to the current lookup.
    // A blanket allowLarger change would fail the committed-debit case.
    failures += check("split debit stored", 3, 2, 1);
    failures += check("split debit NOT stored", 2, 2, 2);
    for (int mask = 0; mask < 4; ++mask) failures += paired(mask);
    return failures ? 1 : 0;
}
