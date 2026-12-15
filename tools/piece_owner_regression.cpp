// Replay persisted piece records through the client owner and scan decisions.
#include "../src/common/pieceowner.h"
#include <cstdio>
int main()
{
    piecerec::PieceHeader h;
    h.key = "12-wall.mod@3,41@1003,-205,100";
    h.writerSlot = 1;
    h.ownerSlot = 2;
    h.generation = 7;
    h.flags = piecerec::kPrFlagRemoved;
    piecerec::PieceBody body;
    body.reason = coopbuild::kBuildReasonDismantled;
    std::vector<char> record;
    if (!piecerec::EncodePieceRecord(&record, h, body)) return 1;
    piecerec::PieceHeader loaded;
    if (piecerec::DecodePieceRecord(&record[0], record.size(), &loaded, &body) != piecerec::kPrOk) return 2;
    if (coopowner::PieceOwnerOfBytes(&record[0], record.size()) != -1 ||
        coopowner::ScanMineOf(1, coopowner::LivePieceOwner(loaded), 1) != coopowner::kSmMine) return 3;
    loaded.flags = 0;
    if (coopowner::LivePieceOwner(loaded) != 2 ||
        coopowner::ScanMineOf(1, coopowner::LivePieceOwner(loaded), 1) != coopowner::kSmOtherRecord) return 4;
    std::puts("PASS: removed piece carries no owner; live foreign piece still vetoes own scan.");
    return 0;
}
