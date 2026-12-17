// v100 x64, same invocation as test_writer_return.cpp.
#include "../src/common/itemescrow.h"
#include "../src/common/handrec.h"
#include <cstdio>

static int run(int verdict, int moved)
{
    using namespace coopesc;
    const int returned = verdict == hovrec::kVNot;
    int chest = returned ? 2 : 1, host = 2, guest = 0;
    const bool blocked = ReturnedBoxTake(verdict == hovrec::kVNot, 1, 0, 0, 0, 1, 1, 0, 0);
    const int action = LateTakeAction(1, 0, 0, 0, blocked);
    if (action == kLtPlace) ++guest;
    if (guest && moved) { --guest; ++host; }
    // Recovery cannot retrieve an item given to a different player.
    if (returned && guest) --guest;
    const int total = chest + guest + host;
    const bool pass = total == 4 && (!returned || host == 2)
        && action == (returned ? kLtAnswerNo : kLtPlace);
    std::printf("%s verdict=%d move=%d total=%d placed=%d\n",
        pass ? "PASS" : "FAIL", verdict, moved, total, action == kLtPlace);
    return pass ? 0 : 1;
}

int main()
{
    int errors = run(hovrec::kVNot, 1);
    errors += run(hovrec::kVNot, 0);
    errors += run(hovrec::kVUnknown, 1);
    errors += run(hovrec::kVNone, 0);
    using namespace coopesc;
    if (ReturnedBoxTake(1,1,0,0,0,1,2,0,0) || ReturnedBoxTake(1,1,0,0,0,1,1,0,2)
        || ReturnedBoxTake(1,0,0,0,0,1,1,0,0) || ReturnedBoxTake(1,1,1,0,0,1,1,0,0)
        || ReturnedBoxTake(1,1,0,1,0,1,1,0,0) || ReturnedBoxTake(1,1,0,0,1,1,1,0,0)
        || LateTakeAction(0,0,0,0,1) != kLtNone) ++errors;
    return errors ? 1 : 0;
}
