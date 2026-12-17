#pragma once
#include "handrec.h"
#include "paritywire.h"

namespace hovrec
{
// Each source cell and transfer ID must have exactly one claimant.
inline bool SplitClaims(const std::vector<std::string>& lines, const std::string& key,
                       int owner, int writer, unsigned long long mark, size_t limit, std::vector<HandLine>* out)
{
    if (owner < 0 || writer != owner || !mark) return false;
    std::vector<HandLine> found;
    for (size_t i = 0; i < lines.size(); ++i)
    {
        HandLine l;
        if (!HandLineParse(lines[i], &l)) return false;
        if (!IsOpen(l.state) || l.where != "b:" + key) continue;
        if (found.size() >= limit || l.role != kRoleSrc || l.kind != kKindBox || l.state != kStHeld ||
            l.bagHas || l.holderSlot != owner || l.askerSlot < 0 || !l.seqE || l.seqE > mark) return false;
        for (size_t j = 0; j < found.size(); ++j)
        {
            const HandLine& prev = found[j];
            if ((prev.askerSlot == l.askerSlot && prev.reqId == l.reqId) ||
                (prev.section == l.section && prev.x == l.x && prev.y == l.y)) return false;
        }
        found.push_back(l);
    }
    out->swap(found);
    return !out->empty();
}

template<class Item>
inline int SplitStack(const std::vector<cooppar::ParityItem>& rows, const HandLine& l, const Item& cf)
{
    int qty = 0;
    for (size_t i = 0; i < rows.size(); ++i)
    {
        const cooppar::ParityItem& r = rows[i];
        if (r.section != l.section || r.x != l.x || r.y != l.y) continue;
        if (qty || r.quantity <= 0 || !r.bag.empty() || r.unique || cf.unique ||
            r.baseSid != cf.baseSid || r.companySid != cf.companySid || r.materialSid != cf.materialSid ||
            r.colorSid != cf.colorSid || r.functionKind != cf.functionKind || r.charges != cf.charges ||
            !LineItemMatch(1, 1, 1, 1, r.quality, cf.quality, 1, r.level, cf.level, 0)) return 0;
        qty = r.quantity;
    }
    return qty;
}

// Compare the saved engine stack with the applied record. The final count alone
// cannot distinguish a restored split from the remainder of a larger stack.
template<class Item>
inline bool SplitRestored(const std::vector<cooppar::ParityItem>& before,
                          const std::vector<cooppar::ParityItem>& after,
                          const std::vector<HandLine>& claims, const std::vector<Item>& items,
                          std::vector<HandLine>* receipts)
{
    if (before.size() != after.size() || claims.size() != items.size()) return false;
    unsigned int expected = cooppar::ParityDigestOf(before);
    std::vector<HandLine> proven;
    for (size_t i = 0; i < claims.size(); ++i)
    {
        const HandLine& l = claims[i];
        const Item& cf = items[i];
        const int old = SplitStack(before, l, cf);
        const int now = SplitStack(after, l, cf);
        if (cf.quantity <= 0 || old <= 0 || now <= 0) return false;
        if (now == old) continue; // The stored debit still needs ordinary recovery.
        if (now - old != cf.quantity) return false;
        expected -= cooppar::ParityItemHash(l.section, l.x, l.y, cf.baseSid, old, cf.quality);
        expected += cooppar::ParityItemHash(l.section, l.x, l.y, cf.baseSid, now, cf.quality);
        proven.push_back(l);
    }
    // Account for the entire record before crediting even one request.
    if (proven.empty() || expected != cooppar::ParityDigestOf(after)) return false;
    receipts->swap(proven);
    return true;
}
}
