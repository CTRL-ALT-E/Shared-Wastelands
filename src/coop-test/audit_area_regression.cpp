// S01/S03: exercise real area-file replacement and recovery without the game.
// Run with a unique test mirror path in an empty writable directory.
#include "../common/areastate.h"
#include <cstdio>

int main(int argc, char** argv)
{
    if (argc != 2) return 2;
    const std::string mirror(argv[1]);
    const std::string area = areastate::AreaName(mirror);
    const std::string tmp = areastate::TmpName(mirror);
    if (areastate::There(area) || areastate::There(tmp)) return 2;

    areastate::Head head;
    head.key = "zone.4.5";
    head.saveHave = 1;
    const std::vector<char> base;
    std::vector<char> save(4096, 'a');
    unsigned long long firstSize = 0, size = 0, time = 0;
    DWORD error = 0;
    for (unsigned generation = 100; generation < 120; ++generation)
    {
        head.gen = generation;
        save[0] = static_cast<char>(generation);
        if (areastate::Commit(mirror, head, save, base, &error) != areastate::kStepNone ||
            !areastate::FileStat(area, &size, &time) || areastate::There(tmp))
            return 3;
        if (generation == 100) firstSize = size;
        if (size != firstSize) return 4;
    }

    // Simulate a torn write after a good generation and go through the real reader.
    const std::vector<char> torn(32, 'x');
    if (areastate::WriteWhole(tmp, torn, 1, &error) != areastate::kStepNone) return 5;
    areastate::Head loaded;
    std::vector<char> loadedSave, loadedBase;
    areastate::LoadOut result;
    if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &result) != areastate::kPickArea ||
        loaded.gen != 119 || loadedSave != save || !loadedBase.empty()) return 6;

    // A flushed newer temporary generation must win even when the committed copy is damaged.
    head.gen = 120;
    save.assign(65536, 'n');
    head.baseKept = 1;
    const std::vector<char> keptBase(8192, 'b');
    std::vector<char> next;
    if (!areastate::Format(head, save, keptBase, &next) ||
        areastate::WriteWhole(tmp, next, 1, &error) != areastate::kStepNone ||
        areastate::WriteWhole(area, torn, 1, &error) != areastate::kStepNone) return 7;
    if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &result) != areastate::kPickTmp ||
        loaded.gen != 120 || loadedSave != save || loadedBase != keptBase || areastate::There(tmp)) return 8;

    // Replacing larger content with smaller content must truncate the old bytes, not retain/append them.
    for (unsigned generation = 121; generation < 201; ++generation)
    {
        head.gen = generation;
        save.assign(generation % 2 ? 4096 : 65536, static_cast<char>(generation));
        if (areastate::Commit(mirror, head, save, keptBase, &error) != areastate::kStepNone ||
            !areastate::FileStat(area, &size, &time) || size > save.size() + keptBase.size() + 4096 ||
            areastate::There(tmp)) return 9;
        if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &result) != areastate::kPickArea ||
            loaded.gen != generation || loadedSave != save || loadedBase != keptBase) return 10;
    }
    // A whole but older temporary copy must not roll back the latest saved generation.
    head.gen = 150;
    if (!areastate::Format(head, std::vector<char>(4096, 'o'), keptBase, &next) ||
        areastate::WriteWhole(tmp, next, 1, &error) != areastate::kStepNone) return 11;
    if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &result) != areastate::kPickArea ||
        loaded.gen != 200 || loadedSave != save || loadedBase != keptBase || areastate::There(tmp)) return 12;

    // Model interruption at different write offsets, including a missing header and a partial payload.
    head.gen = 201;
    const std::vector<char> pendingSave(12288, 'p');
    if (!areastate::Format(head, pendingSave, keptBase, &next)) return 13;
    const size_t cuts[] = { 0, 1, 16, 32, next.size() / 2, next.size() - 1 };
    for (size_t i = 0; i < sizeof(cuts) / sizeof(cuts[0]); ++i)
    {
        const std::vector<char> partial(next.begin(), next.begin() + cuts[i]);
        if (areastate::WriteWhole(tmp, partial, 1, &error) != areastate::kStepNone) return 14;
        areastate::LoadOut partialResult;
        if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &partialResult) != areastate::kPickArea ||
            loaded.gen != 200 || loadedSave != save || loadedBase != keptBase || areastate::There(tmp)) return 15;
    }
    // A complete-length write with damaged payload is not a recoverable newer generation.
    std::vector<char> corrupt = next;
    corrupt.back() ^= 1;
    if (areastate::WriteWhole(tmp, corrupt, 1, &error) != areastate::kStepNone) return 16;
    areastate::LoadOut corruptResult;
    if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &corruptResult) != areastate::kPickArea ||
        loaded.gen != 200 || loadedSave != save || loadedBase != keptBase || areastate::There(tmp)) return 17;

    // Deny rename while allowing readers: the real commit must retain its flushed newer temp,
    // and a second commit must never overwrite that only good copy before it can be promoted.
    HANDLE held = U8CreateFile(area.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                              0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
    if (held == INVALID_HANDLE_VALUE) return 18;
    const int blocked = areastate::Commit(mirror, head, pendingSave, keptBase, &error);
    head.gen = 202;
    const int retryBlocked = areastate::Commit(mirror, head, std::vector<char>(4096, 'q'), keptBase, &error);
    std::vector<char> retained;
    int retainedThere = 0;
    const bool retainedRead = areastate::ReadAll(tmp, &retained, &retainedThere);
    areastate::LoadOut heldResult;
    const int heldPick = areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &heldResult);
    const bool heldOk = blocked == areastate::kStepRename && retryBlocked == areastate::kStepRename &&
        retainedRead && retained == next && heldPick == areastate::kPickTmp && loaded.gen == 201 &&
        loadedSave == pendingSave && loadedBase == keptBase && heldResult.finished == 0 && areastate::There(tmp);
    ::CloseHandle(held);
    if (!heldOk) return 19;
    areastate::LoadOut releasedResult;
    if (areastate::LoadArea(mirror, &loaded, &loadedSave, &loadedBase, &releasedResult) != areastate::kPickTmp ||
        loaded.gen != 201 || loadedSave != pendingSave || loadedBase != keptBase ||
        releasedResult.finished == 0 || areastate::There(tmp)) return 20;

    std::puts("PASS: 100 replacements, grow/shrink, exact save/base recovery, six partial-write offsets, CRC damage, newer/older temp policy, rename failure/retry preserves flushed temp, recovery after unlock.");
    return 0;
}
