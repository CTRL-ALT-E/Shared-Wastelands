// Pure packing for native Host/Join controls. The measured status band is never reused.
#pragma once
#include "panelfit.h"
namespace coopui {
struct FoldedMenuFit { int row, gap, listH, contentH; };
inline FoldedMenuFit FoldedMenuPack(int top, int bottom, int rows, int preferredRow)
{
    FoldedMenuFit f;
    f.row = preferredRow < kPanelMinRowH ? kPanelMinRowH : preferredRow;
    const int minimumList = 2 * f.row; // native list header and one readable item retain their original height
    int available = bottom > top ? bottom - top : 0;
    while (f.row > kPanelMinRowH && minimumList + rows * (f.row + PanelGapOf(f.row)) + PanelGapOf(f.row) > available) --f.row;
    f.gap = PanelGapOf(f.row);
    f.listH = available - rows * (f.row + f.gap) - f.gap;
    if (f.listH < minimumList) f.listH = minimumList;
    f.contentH = top + f.listH + f.gap + rows * (f.row + f.gap);
    return f; // if contentH > bottom the native ScrollView exposes every row; do not shrink text below its supported minimum
}
}
