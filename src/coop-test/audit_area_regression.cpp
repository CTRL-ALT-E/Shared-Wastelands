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

    std::puts("PASS: 20 area replacements kept a constant size and recovered the last good payload after a torn write.");
    return 0;
}
