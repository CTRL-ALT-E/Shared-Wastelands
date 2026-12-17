#include "../src/common/townkeep.h"
#include <cstdio>

using namespace townkeep;
using namespace zonekeep;

static int check(bool nearBase, bool withCamp, bool emit = false)
{
    std::vector<KeptPiece> city(2);
    city[0].key = "house"; city[0].tmpl = "4092-TwoStorey.mod";
    city[0].ownerSlot = 1; city[0].hasTown = 1; city[0].townHand[1] = 123;
    city[1].key = "chest"; city[1].tmpl = "1459-gamedata.base";
    city[1].ownerSlot = 1; city[1].hostKey = city[0].key;
    std::set<std::string> world;
    world.insert(TownHandText(city[0].townHand));
    std::vector<TownRow> said, out;
    if (nearBase) { TownRow base; base.owner = 1; base.name = "Camp"; said.push_back(base); }
    NearStats ns;
    MadeStats ms;
    NearOutpostsTake(said, city, world, &out, &ns);
    OutpostsFromPieces(said, city, world, ns.overKeys, &out, &ms);
    if (!out.empty() || ms.worldTown != 2) return 1;
    if (withCamp)
    {
        KeptPiece gate; gate.key = "gate"; gate.tmpl = "gate.mod"; gate.ownerSlot = 1;
        city.push_back(gate);
        TownRow camp; camp.owner = 1; camp.name = "Camp"; camp.keys.push_back(gate.key);
        out.push_back(camp);
    }
    if (emit)
    {
        std::printf("%s---\n%s", EncodeKept(city).c_str(), EncodeTownsFile(kKeptTownsHeader, out, true, 1).c_str());
        return 0;
    }
    std::vector<KeptPiece> old, kept;
    std::string why;
    std::vector<TownRow> previous;
    if (!DecodeKept(EncodeKept(city), &old, &why) ||
        !DecodeTownsFile(EncodeTownsFile(kKeptTownsHeader, out, true, 1), kKeptTownsHeader, true, &previous, &why))
    { std::printf("decode failed %s\n", why.c_str()); return 1; }
    std::vector<KeptState> state;
    MergeStats merge;
    if (withCamp)
    {
        KeptPiece wall; wall.key = "wall"; wall.tmpl = "wall.mod"; wall.ownerSlot = 1;
        kept.push_back(wall);
    }
    const size_t fresh = kept.size();
    MergeUndone(old, std::vector<KeptState>(old.size()), &kept, &state, &merge);
    if (kept.size() != fresh + city.size() || kept[fresh+1].hostKey != "house" || kept[fresh].ownerSlot != 1) return 1;
    int added = 0;
    said = SaidWithCarried(said, previous, &added);
    KeptTownStats ts;
    KeptTownsOf(said, kept, &out, &ts);
    CarryStats cs;
    CarryKeptKeys(previous, kept, &out, &cs);
    world.clear();
    NearOutpostsTake(said, kept, world, &out, &ns, fresh);
    OutpostsFromPieces(said, kept, world, ns.overKeys, &out, &ms, fresh);
    const std::set<std::string> keys = OutpostKeys(out);
    if (withCamp && (!keys.count("gate") || !keys.count("wall"))) { std::puts("FAIL real outpost"); return 1; }
    const int wrong = (int)(keys.count("house") + keys.count("chest"));
    std::printf("%s second reset nearBase=%d camp=%d city keys assigned to outposts=%d\n", wrong ? "FAIL" : "PASS", nearBase, withCamp, wrong);
    return wrong;
}

int main(int argc, char** argv)
{
    if (argc == 2 && !std::strcmp(argv[1], "--fixture")) return check(false, false, true);
    return check(false, false) + check(true, false) + check(false, true) + check(true, true);
}
