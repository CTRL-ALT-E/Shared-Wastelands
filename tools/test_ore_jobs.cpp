#include "../src/common/joblog.h"
#include "../src/common/orejobs.h"
#include <cstdio>
#include <string>

int main()
{
    const char* keys[] = {"42248-gamedata.base@21,32@-494304,36109,16503",
                          "42249-gamedata.base@20,32@-527640,18827,10221",
                          "47237-rebirth.mod@22,32@-440444,40054,14735"};
    unsigned int old[][5] = {{0,2070,11111,176,143676752u},{0,2069,11111,673,3613037056u},{0,2071,11111,489,2916625920u}};
    using namespace orejobs;
    Hints hints, loaded;
    if (!Remember(hints,Id(old[0]),keys[0]) || !Remember(hints,Id(old[1]),keys[1]) ||
        Remember(hints,Id(old[2]),keys[2])) return 1;
    const std::string file=Encode(hints,"world");
    if (Decode(file,"foreign",loaded) || Decode(file+"bad","world",loaded) ||
        !Decode(file,"world",loaded) || loaded!=hints) return 1;
    if (!Missing(loaded,false,87,old[1],false).empty() || !Missing(loaded,true,88,old[1],false).empty() ||
        Exact(keys[0],keys[1],true) || Exact(keys[0],keys[0],false) ||
        !Missing(loaded,true,87,old[2],false).empty()) return 1;
    ++old[1][4];
    if (!Missing(loaded,true,87,old[1],false).empty()) return 1;
    --old[1][4];
    int failures = 0;
    for (int restart = 0; restart < 2; ++restart)
    {
        bool live[] = {restart == 0,false,true};
        for (int i = 0; i < 3; ++i)
        {
            const std::string target=Missing(loaded,true,87,old[i],live[i]);
            if (!live[i] && Exact(target,keys[i],true)) live[i]=true;
            if (!Missing(loaded,true,87,old[i],live[i]).empty()) return 1;
            int kind = coopjobs::JobTargetKind(1, old[i][0], old[i][3], old[i][4], live[i]);
            if (kind == coopjobs::kJobTgtMissing) { std::printf("FAIL restart=%d missing %s\n", restart, keys[i]); ++failures; }
        }
    }
    if (!Remember(loaded,Id(old[0]),keys[1]) || !Missing(loaded,true,87,old[0],false).empty()) return 1;
    if (!failures) std::puts("PASS ore hints, guest reconnect and restart, stale/ambiguous/host/live/machine exclusions");
    return failures != 0;
}
