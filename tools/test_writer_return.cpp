// v100 x64 standalone. See TEST_VALIDATION.md. No engine or peer simulation.
#include "../src/common/boxrec.h"
#include "../src/common/itemreturn.h"
#include <cstdio>

#define CHECK(x) do { if (!(x)) { std::printf("FAIL line %d: %s\n", __LINE__, #x); return 1; } } while (0)

static int run(bool interruptedBeforeWrite, bool changeLine)
{
    using namespace coopbrec;
    using namespace coopret;
    ReturnMsg m;
    m.asker = 1; m.holder = 0; m.reqId = 967220476;
    m.ledgerId = LedgerId(m.asker, m.reqId);
    m.boxKey = "1459-gamedata.base@20,32@-511724,32068,15735"; m.section = "backpack_content"; m.item = "plate";
    std::vector<char> wire;
    CHECK(EncodeReturn(m, &wire));
    BoxLedger disk; disk.line = 11;
    int units = 1, last = -1;
    for (int i = 0; i < 3; ++i)
    {
        // Writer A, successor B, then original holder resumes writing locally.
        const int writer = Target(i == 2, 0, i + 2, -1, -1);
        CHECK(writer == (i == 2 ? 0 : i + 2));
        CHECK(SendDue(kTrScan, writer, last, 0));
        last = writer;
        ReturnMsg r;
        CHECK(DecodeReturn(&wire[0], wire.size(), &r));
        CHECK(HolderDecide(1, 1, 0, 0, 0) == kHdNotHolder);
        CHECK(PlaceReady(1, 0, 1) == kPrSeen);
        CHECK(PlaceReady(1, 0, 0) == kPrReady);
        const int found = BoxLedgerFind(disk, r.holder, r.ledgerId);
        const int action = HolderDecide(1, 1, 1, 0, LedgerSaysIn(found, 0));
        std::vector<BoxLedgerEntry> add, del;
        if (action == kHdPlaceBox)
        {
            if (!i && interruptedBeforeWrite) continue; // neither item nor receipt persisted
            ++units;
            BoxLedgerEntrySet(&add, r.holder, r.ledgerId);
        }
        else CHECK(action == kHdAlreadyIn);
        CHECK(units == 2);
        BoxLedger next;
        BoxLedgerForWrite(!(changeLine && i == 1), disk, 1, disk, 12, add, del, &next);
        std::vector<char> bytes;
        BoxHeader h;
        h.key = r.boxKey; h.writerSlot = writer; h.generation = i + 1;
        std::vector<cooppar::ParityItem> items(1);
        items[0].section = r.section; items[0].baseSid = "42159-gamedata.base";
        items[0].quantity = units; items[0].x = 3;
        CHECK(EncodeBoxRecord(&bytes, h, items, &next));
        BoxHeader loaded;
        items.clear();
        CHECK(DecodeBoxRecord(&bytes[0], bytes.size(), &loaded, &items, &disk) == kBrOk);
        CHECK(loaded.writerSlot == writer && loaded.key == r.boxKey);
        CHECK(items.size() == 1 && items[0].quantity == 2 && items[0].baseSid == "42159-gamedata.base");
        units = items[0].quantity;
        CHECK(BoxLedgerFind(disk, r.holder, r.ledgerId) != kBlAbsent);
        CHECK(BoxLedgerFind(disk, r.holder, LedgerId(2, r.reqId)) == kBlAbsent);
        CHECK(BoxLedgerFind(disk, 1, r.ledgerId) == kBlAbsent);
        // Lose the first replies. Only the final writer's reply reaches the requester.
        AnswerMsg a, reply;
        a.asker = r.asker; a.holder = r.holder; a.reqId = r.reqId;
        a.answer = action == kHdPlaceBox ? PlaceAnswer(1, 0, 0) : kAnsAlreadyIn;
        CHECK(EncodeAnswer(a, &bytes));
        CHECK(OnAnswer(kAnsWait, 0) == kAaStale);
        if (i == 2)
        {
            CHECK(DecodeAnswer(&bytes[0], bytes.size(), &reply));
            CHECK(reply.reqId == m.reqId && reply.asker == m.asker && reply.holder == m.holder);
            CHECK(reply.answer == kAnsAlreadyIn && OnAnswer(reply.answer, 1) == kAaEnd);
        }
    }
    std::printf("PASS interruptedBeforeWrite=%d changeLine=%d units=%d\n", interruptedBeforeWrite, changeLine, units);
    return 0;
}

int main()
{
    return run(false, false) || run(false, true) || run(true, false) || run(true, true);
}
