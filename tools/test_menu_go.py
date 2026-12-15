"""Exercise the actual menu enable decision with folded address controls and busy states."""
import os
from pathlib import Path
import subprocess
import tempfile
from test_renamed_profile import ROOT, function


def main():
    ui=(ROOT/'src/coop-plugin/ui.cpp').read_text()
    policy=(ROOT/'src/common/panelstatus.h').read_text()
    world_button=next(line for line in policy.splitlines() if line.startswith('inline int WorldButtonLit('))
    code=r'''#include <string>
#include <assert.h>
#include <stdio.h>
namespace coopui {
''' + world_button + r'''
}
int g_panelScreen=2, g_panelMode=1, g_pressBusy=0, role=0, welcome=0;
bool g_previewAddress=false, linked=false;
unsigned long long g_friendSelId=0;
std::string g_worldSel;
void* g_resetProc=0;
const int kRoleClient=2;
int ConfigRole(){return role;}
int StoreWelcomedThisLink(){return welcome;}
bool StoreLinkIsUp(){return linked;}
''' + function(ui,'static bool PanelGoAllowed()') + r'''
int main(){
    assert(!PanelGoAllowed()); // Steam-first empty selection cannot use a saved address
    g_friendSelId=42; assert(PanelGoAllowed());
    g_pressBusy=1; assert(!PanelGoAllowed()); g_pressBusy=0;
    role=kRoleClient; welcome=1; linked=true; assert(!PanelGoAllowed());
    linked=false; assert(PanelGoAllowed());
    g_friendSelId=0; assert(!PanelGoAllowed());
    g_previewAddress=true; assert(PanelGoAllowed()); // explicit direct-address choice
    g_panelMode=0; g_panelScreen=1; assert(!PanelGoAllowed());
    g_worldSel="disposable-world"; assert(PanelGoAllowed());
    g_resetProc=(void*)1; assert(!PanelGoAllowed()); g_resetProc=0;
    g_pressBusy=1; assert(!PanelGoAllowed());
    puts("PASS menu: folded empty join, friend selection, busy/connected, direct address, selected world/reset controls");
    return 0;
}
'''
    output=ROOT/'build/validation'; output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='menu-go-',dir=output) as name:
        temp=Path(name); (temp/'fixture.cpp').write_text(code)
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\ncl /nologo /EHsc /O2 /MD fixture.cpp /Fefixture.exe\n')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        subprocess.run([str(temp/'fixture.exe')],cwd=temp,check=True)


if __name__=='__main__': main()
