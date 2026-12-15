// Synthetic whole and interrupted area states, using the same parser and selector as LoadArea.
#include "../src/common/areastate_format.h"
#include <cstdio>
using namespace areastate;

int main()
{
    Head committed;
    committed.key = "zone.4.5";
    committed.gen = 42;
    committed.saveHave = committed.baseKept = 1;
    std::vector<char> save(67, '\0'), base(33, '\n'), oldBytes, nextBytes;
    if (!Format(committed, save, base, &oldBytes)) return 1;
    Head old;
    std::vector<char> recoveredSave, recoveredBase;
    if (Parse(oldBytes, &old, &recoveredSave, &recoveredBase) != kParseOk ||
        old.gen != 42 || recoveredSave != save || recoveredBase != base) return 2;

    Head pending = committed;
    pending.gen++;
    save[10] = 's';
    base[10] = 'b';
    if (!Format(pending, save, base, &nextBytes)) return 3;
    for (size_t n = 0; n < nextBytes.size(); ++n)
    {
        const std::vector<char> prefix(nextBytes.begin(), nextBytes.begin() + n);
        Head parsed;
        const bool whole = Parse(prefix, &parsed, 0, 0) == kParseOk;
        if (whole || Pick(1, old.gen, whole, parsed.gen) != kPickArea ||
            Pick(0, 0, whole, parsed.gen) != kPickNone)
        {
            std::fprintf(stderr, "Unexpected recovery at prefix length %lu\n", (unsigned long)n);
            return 4;
        }
    }
    Head next;
    if (Parse(nextBytes, &next, &recoveredSave, &recoveredBase) != kParseOk ||
        next.gen != 43 || recoveredSave != save || recoveredBase != base ||
        Pick(1, old.gen, 1, next.gen) != kPickTmp || Pick(0, 0, 1, next.gen) != kPickTmp ||
        Pick(1, next.gen, 1, next.gen) != kPickArea) return 5;

    nextBytes[nextBytes.size() - kTailLen - 1] ^= 1;
    if (Parse(nextBytes, &next, 0, 0) != kParseCrc) return 6;
    std::printf("PASS: %lu truncated prefixes, exact whole payloads, generation choice and CRC rejection.\n",
                (unsigned long)nextBytes.size());
    return 0;
}
