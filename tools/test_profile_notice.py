"""Compile the real profile refusal publisher with title-screen consumers stubbed.
--baseline-ref reproduces the missing notice on the verified pre-fix runtime.
"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from test_renamed_profile import ROOT, function


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-ref', help='Pre-fix revision expected to fail notice publication')
    args = parser.parse_args()
    source = (subprocess.check_output(['git', 'show', args.baseline_ref + ':src/coop-plugin/store.cpp'], cwd=ROOT, text=True)
              if args.baseline_ref else (ROOT / 'src/coop-plugin/store.cpp').read_text())
    notice = next(line for line in source.splitlines() if line.startswith('void ProfileNotice('))
    code = r'''#include <string>
#include <stdio.h>
std::string target="profile", want="old-store", g_ownStoreName;
std::string g_profNotice, g_loadRefuseLine, g_ownStoreLookupFailedFor;
long long g_profNoticeSeq=0;
int g_ownStoreAuto=1, g_loadRefuseQuiet=1, records=1;
bool redirect=true, g_ownStoreLookupUnreadable=true;
int ConfigOwnSave() { return records; }
bool SaveRedirectWanted() { return redirect; }
std::string OwnStoreLookupTarget() { return target; }
void OwnStoreLookupLoadGone() { g_ownStoreLookupFailedFor.clear(); }
void OwnStoreLookupFailForLoad() { g_ownStoreLookupFailedFor=target; }
std::string OwnAutoStoreWant() { return want; }
void ErrorLog(const std::string&) {}
''' + notice + '\n' + function(source, 'int OwnStoreLookupLoadRefused()') + r'''
#define CHECK(x) do { if(!(x)) { printf("FAIL %d: %s\n", __LINE__, #x); return 1; } } while(0)
int main() {
    CHECK(OwnStoreLookupLoadRefused()==1);
    CHECK(g_loadRefuseQuiet==0);
    CHECK(g_loadRefuseLine.find("Close any program")!=std::string::npos);
    CHECK(g_profNotice==g_loadRefuseLine && g_profNoticeSeq==1);
    // Dismissing a notice does not make a later failed request silent.
    const long long previous=g_profNoticeSeq;
    CHECK(OwnStoreLookupLoadRefused()==1 && g_profNoticeSeq>previous);
    // Unlocked lookup cannot erase this request's failed take; fresh request can recover.
    g_ownStoreLookupUnreadable=false;
    CHECK(OwnStoreLookupLoadRefused()==1);
    OwnStoreLookupLoadGone();
    const long long recovered=g_profNoticeSeq;
    CHECK(OwnStoreLookupLoadRefused()==0 && g_profNoticeSeq==recovered);
    // Disabled records / no redirected profile / explicit test-store stay on original paths.
    g_ownStoreLookupUnreadable=true;
    records=0; CHECK(OwnStoreLookupLoadRefused()==0 && g_profNoticeSeq==recovered);
    records=1; redirect=false; CHECK(OwnStoreLookupLoadRefused()==0 && g_profNoticeSeq==recovered);
    redirect=true; g_ownStoreAuto=0; g_ownStoreName="test-store";
    CHECK(OwnStoreLookupLoadRefused()==0 && g_profNoticeSeq==recovered);
    puts("PASS actionable notice, repeat refusal, request latch, recovery and bypass controls");
    return 0;
}
'''
    output=ROOT/'build/validation'
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='profile-notice-', dir=output) as name:
        temp=Path(name)
        (temp/'fixture.cpp').write_text(code)
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\ncl /nologo /EHsc /O2 /MD fixture.cpp /Fefixture.exe\n')
        subprocess.run(['cmd','/d','/c','compile.bat'], cwd=temp, env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        result=subprocess.run([str(temp/'fixture.exe')],cwd=temp)
        expected=1 if args.baseline_ref else 0
        if result.returncode!=expected: raise SystemExit('Unexpected profile notice outcome')
    print('EXPECTED BASELINE MISSING-NOTICE FAILURE' if args.baseline_ref else 'PASS production profile refusal publication')


if __name__=='__main__': main()
