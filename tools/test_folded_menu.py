"""Sweep the real packing policy, including overflow handled by native scrolling."""
import os
from pathlib import Path
import subprocess
import tempfile
from test_renamed_profile import ROOT


def main():
    code=r'''#include "foldedmenu.h"
#include <assert.h>
#include <stdio.h>
int main(){
 long cases=0,scroll=0;
 const int rows[]={2,4,5,6,9};
 for(int top=0;top<=80;top+=8)for(int height=1;height<=900;height+=3)
 for(int preferred=14;preferred<=42;preferred+=2)for(int i=0;i<5;++i){
  int bottom=top+height;
  coopui::FoldedMenuFit f=coopui::FoldedMenuPack(top,bottom,rows[i],preferred);
  assert(f.row>=coopui::kPanelMinRowH && f.row<=preferred && f.gap>0);
  assert(f.listH>=2*preferred); // native list header/item cannot be compressed to the control row height
  assert(f.contentH==top+f.listH+f.gap+rows[i]*(f.row+f.gap));
  int viewTop=top>f.row?top-f.row:0;
  int viewHeight=bottom-viewTop;
  assert(viewHeight>0 && viewTop+viewHeight==bottom); // viewport never enters helper/status band
  int canvasHeight=f.contentH-viewTop;
  assert(canvasHeight>0);
  if(canvasHeight>viewHeight){++scroll;assert(f.row==coopui::kPanelMinRowH);}
  else assert(f.contentH<=bottom);
  ++cases;
 }
 printf("PASS %ld folded layout cases, %ld minimum-row scroll cases: all controls in canvas, viewport before helper text\n",cases,scroll);
}
'''
    source=(ROOT/'src/coop-plugin/ui.cpp').read_text()
    assert 'FoldedMenuPack(top,bottom,rows,g_layGeom.rowH)' in source
    assert 'bottom=status->getTop()-' in source
    assert 'Kenshi_ScrollViewEmpty' in source and 'view->setCanvasSize(width,fit.contentH-viewTop)' in source
    output=ROOT/'build/validation';output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='folded-menu-',dir=output) as name:
        temp=Path(name);(temp/'fixture.cpp').write_text(code)
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\ncl /nologo /EHsc /O2 /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp /Fefixture.exe\n')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        subprocess.run([str(temp/'fixture.exe')],cwd=temp,check=True)


if __name__=='__main__': main()
