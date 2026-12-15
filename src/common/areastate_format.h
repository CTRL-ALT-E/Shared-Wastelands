#pragma once
/* Portable area-state format and generation selection shared by the loader and recovery tests. */
#include <string>
#include <vector>
#include <cstring>
#include <cstdio>
#include "mirrorkeep.h"

namespace areastate {

const char* const kMagic = "swarea";
const unsigned int kFormat = 1u;
const char* const kMovedOldDir = "moved-old";
inline std::string AreaName(const std::string& mirrorFile) { return mirrorFile + ".area"; }
inline std::string TmpName(const std::string& mirrorFile) { return mirrorFile + ".area.tmp"; }
inline std::string RebuildName(const std::string& mirrorFile) { return mirrorFile + ".area.rebuild"; }

/* CRC-32, IEEE 802.3 reflected (0xEDB88320, init and final xor 0xFFFFFFFF) - the same value coopstore::Crc32 gives (the suite checks it);
   half-byte table, no state */
inline unsigned int Crc32(const char* p, size_t n)
{
    static const unsigned int t[16] = { 0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu, 0x76DC4190u, 0x6B6B51F4u, 0x4DB26158u, 0x5005713Cu,
                                        0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu, 0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu };
    unsigned int c = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; ++i)
    {
        c ^= (unsigned int)(unsigned char)p[i];
        c = (c >> 4) ^ t[c & 15u];
        c = (c >> 4) ^ t[c & 15u];
    }
    return c ^ 0xFFFFFFFFu;
}

/* THE HEADER of one area's state. pending: the save bytes are this game's own save the world server has not confirmed (was: a .unsent
   beside the mirror); sent: that save went up with the link up (its stamp waits for its echo - was the row's own stamp in its unechoed
   list, mirrorkeep::UnsentSideWasSent); rowKnown: line 2 holds the area's row (an area migrated from base files alone has none - the kept
   table's row stands for it); saveHave: save bytes are kept (an area with only a kept base and no mirror file has none). */
struct Head
{
    unsigned long long gen;
    std::string key;
    int pending, sent, rowKnown, saveHave;
    mirrorkeep::KeptRow row;
    int baseKept; unsigned long long baseSeq; long long baseAt; int baseWriter; int baseEmpty;
    Head() : gen(0), pending(0), sent(0), rowKnown(0), saveHave(0), baseKept(0), baseSeq(0), baseAt(0), baseWriter(-1), baseEmpty(0) {}
};

inline bool Flag01(const std::string& s, int* v) { if (s == "0") { *v = 0; return true; } if (s == "1") { *v = 1; return true; } return false; }

/* the whole file; false = not writable (a key with a tab or line break, a row that RowFormat refuses or that names another key, bytes that
   contradict the flags) - nothing is written then */
inline bool Format(const Head& h, const std::vector<char>& save, const std::vector<char>& base, std::vector<char>* out)
{
    if (h.key.empty() || !mirrorkeep::FieldOk(h.key) || h.key.find(' ') != std::string::npos) return false;
    if (h.saveHave == 0 && !save.empty()) return false;
    if (h.baseKept == 0 && !base.empty()) return false;
    if (h.baseAt < 0) return false;
    std::string rowLine = "-\n";
    if (h.rowKnown != 0 && (h.row.key != h.key || !mirrorkeep::RowFormat(h.row, &rowLine))) return false;
    const std::string head = std::string(kMagic) + "\t" + mirrorkeep::U64Text(kFormat) + "\t" + mirrorkeep::U64Text(h.gen) + "\t" + h.key
                           + "\t" + (h.pending != 0 ? "1" : "0") + "\t" + (h.sent != 0 ? "1" : "0") + "\t" + (h.rowKnown != 0 ? "1" : "0") + "\t" + (h.saveHave != 0 ? "1" : "0")
                           + "\t" + (h.baseKept != 0 ? "1" : "0") + "\t" + mirrorkeep::U64Text(h.baseSeq) + "\t" + mirrorkeep::I64Text(h.baseAt) + "\t" + mirrorkeep::I64Text((long long)h.baseWriter)
                           + "\t" + (h.baseEmpty != 0 ? "1" : "0") + "\t" + mirrorkeep::U64Text((unsigned long long)save.size()) + "\t" + mirrorkeep::U64Text((unsigned long long)base.size()) + "\n";
    std::vector<char> b;
    b.reserve(head.size() + rowLine.size() + save.size() + base.size() + 16);
    b.insert(b.end(), head.begin(), head.end());
    b.insert(b.end(), rowLine.begin(), rowLine.end());
    b.insert(b.end(), save.begin(), save.end());
    b.insert(b.end(), base.begin(), base.end());
    const std::string tail = "end\t" + mirrorkeep::Hex8(Crc32(b.empty() ? "" : &b[0], b.size())) + "\n";
    b.insert(b.end(), tail.begin(), tail.end());
    out->swap(b);
    return true;
}

/* what a read of one copy found */
enum { kParseOk = 0, kParseNoFile = 1, kParseBadHeader = 2, kParseTorn = 3, kParseCrc = 4, kParseBadRow = 5 };
inline const char* ParseName(int v)
{
    return v == kParseOk ? "whole" : v == kParseNoFile ? "none" : v == kParseBadHeader ? "not an area state header" : v == kParseTorn ? "TORN (shorter or longer than its header says)"
         : v == kParseCrc ? "CRC FAILED" : v == kParseBadRow ? "its row does not read" : "?";
}
const size_t kTailLen = 13;   /* "end\t" + 8 hex + "\n" */
inline int Parse(const std::vector<char>& b, Head* h, std::vector<char>* save, std::vector<char>* base)
{
    const char* p = b.empty() ? "" : &b[0];
    size_t nl1 = 0;
    while (nl1 < b.size() && nl1 < 4096 && p[nl1] != '\n') ++nl1;
    if (nl1 >= b.size() || p[nl1] != '\n') return b.size() < 4096 ? (int)kParseTorn : (int)kParseBadHeader;
    std::vector<std::string> f;
    mirrorkeep::SplitTabs(std::string(p, nl1), &f);
    if (f.size() != 15 || f[0] != kMagic || f[1] != mirrorkeep::U64Text(kFormat)) return kParseBadHeader;
    Head x;
    unsigned long long saveLen = 0, baseLen = 0; long long w = 0;
    if (!mirrorkeep::ParseU64(f[2], &x.gen) || f[3].empty()) return kParseBadHeader;
    x.key = f[3];
    if (!Flag01(f[4], &x.pending) || !Flag01(f[5], &x.sent) || !Flag01(f[6], &x.rowKnown) || !Flag01(f[7], &x.saveHave) || !Flag01(f[8], &x.baseKept)) return kParseBadHeader;
    if (!mirrorkeep::ParseU64(f[9], &x.baseSeq) || !mirrorkeep::ParseI64(f[10], &x.baseAt) || x.baseAt < 0 || !mirrorkeep::ParseI64(f[11], &w) || w < -2147483647LL || w > 2147483647LL) return kParseBadHeader;
    x.baseWriter = (int)w;
    if (!Flag01(f[12], &x.baseEmpty) || !mirrorkeep::ParseU64(f[13], &saveLen) || !mirrorkeep::ParseU64(f[14], &baseLen)) return kParseBadHeader;
    size_t nl2 = nl1 + 1;
    while (nl2 < b.size() && p[nl2] != '\n') ++nl2;
    if (nl2 >= b.size()) return kParseTorn;
    const size_t body = nl2 + 1;
    if (saveLen > (unsigned long long)b.size() || baseLen > (unsigned long long)b.size() || (unsigned long long)body + saveLen + baseLen + kTailLen != (unsigned long long)b.size()) return kParseTorn;
    const size_t tailAt = b.size() - kTailLen;
    const std::string tail(p + tailAt, kTailLen);
    unsigned int crc = 0;
    if (tail.compare(0, 4, "end\t") != 0 || tail[kTailLen - 1] != '\n' || !mirrorkeep::ParseHex8(tail.substr(4, 8), &crc)) return kParseTorn;
    if (crc != Crc32(p, tailAt)) return kParseCrc;
    const std::string rowLine(p + nl1 + 1, nl2 - nl1 - 1);
    if (x.rowKnown != 0) { if (!mirrorkeep::RowParse(rowLine, &x.row) || x.row.key != x.key) return kParseBadRow; }
    else if (rowLine != "-") return kParseBadRow;
    if ((x.saveHave == 0 && saveLen != 0) || (x.baseKept == 0 && baseLen != 0)) return kParseBadHeader;
    *h = x;
    if (save != 0) save->assign(p + body, p + body + (size_t)saveLen);
    if (base != 0) base->assign(p + body + (size_t)saveLen, p + body + (size_t)saveLen + (size_t)baseLen);
    return kParseOk;
}

/* OF THE TWO SLOTS, THE NEWEST WHOLE COPY: both whole - the higher generation (a tie: .area); one whole - that one; none - nothing */
enum { kPickNone = 0, kPickArea = 1, kPickTmp = 2 };
inline int Pick(int areaOk, unsigned long long areaGen, int tmpOk, unsigned long long tmpGen)
{
    if (areaOk != 0 && tmpOk != 0) return tmpGen > areaGen ? (int)kPickTmp : (int)kPickArea;
    if (areaOk != 0) return kPickArea;
    return tmpOk != 0 ? (int)kPickTmp : (int)kPickNone;
}

} // namespace areastate
