"""Exercise the actual title notice poll across automatic failed-load cleanup."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from test_renamed_profile import ROOT, function


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-ref')
    args=parser.parse_args()
    source=(subprocess.check_output(['git','show',args.baseline_ref+':src/coop-plugin/ui.cpp'],cwd=ROOT,text=True)
            if args.baseline_ref else (ROOT/'src/coop-plugin/ui.cpp').read_text())
    code=r'''#include <string>
#include <stdio.h>
long long g_modsRefusalShown=-1, seq=0;
int g_modsNoticeRaised=0,g_pressBusy=0,wanted=0,welcomed=0,role=1;
const int kRoleSingle=0;
int ConfigRole(){return role;}
std::string g_modsNoticeText,g_noticeText,text;
std::string StoreModsRefusal(long long* out){*out=seq;return text;}
int StoreWelcomedThisLink(){return welcomed;}
void UiRaiseNotice(const std::string& s){g_noticeText=s;wanted=1;}
void UiClearNotice(){wanted=0;}
void DebugLog(const char*){}
''' + function(source,'static void UiModsRefusalPoll()') + r'''
#define CHECK(x) do { if(!(x)){printf("FAIL %d: %s\n",__LINE__,#x);return 1;} } while(0)
int main(){
 text="Your multiplayer profile index could not be read. Close any program using it and try joining again.";
 ++seq;UiModsRefusalPoll();CHECK(wanted==1 && g_noticeText==text);
 text.clear();++seq;role=kRoleSingle;welcomed=1;UiModsRefusalPoll();CHECK(wanted==1); // ConfigLeave after actual automatic Host load refusal
 UiClearNotice();CHECK(wanted==0); // player's OK still dismisses
 text="same failure again";++seq;UiModsRefusalPoll();CHECK(wanted==1);
 text.clear();++seq;role=1;welcomed=1;UiModsRefusalPoll();CHECK(wanted==0); // later successful WELCOME clears an obsolete notice
 wanted=1;g_noticeText="another feature";g_modsNoticeText="old refusal";g_modsNoticeRaised=1;
 ++seq;UiModsRefusalPoll();CHECK(wanted==1 && g_noticeText=="another feature");
 UiClearNotice();g_pressBusy=1;text="press refusal";++seq;UiModsRefusalPoll();CHECK(wanted==0); // PressTick owns its box
 puts("PASS title notice survives failed-load leave; OK, successful welcome, other notice and busy-press controls");
 return 0;
}
'''
    output=ROOT/'build/validation';output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='title-refusal-',dir=output) as name:
        temp=Path(name);(temp/'fixture.cpp').write_text(code)
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\ncl /nologo /EHsc /O2 /MD fixture.cpp /Fefixture.exe\n')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        result=subprocess.run([str(temp/'fixture.exe')],cwd=temp)
        if result.returncode!=(1 if args.baseline_ref else 0):raise SystemExit('Unexpected title refusal outcome')
    print('EXPECTED BASELINE NOTICE-CLEANUP FAILURE' if args.baseline_ref else 'PASS production title notice lifecycle')


if __name__=='__main__': main()
