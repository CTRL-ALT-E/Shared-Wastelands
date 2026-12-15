"""Production take-readiness / request-refusal lifecycle. --baseline expects the ee3a0a1 unlock race to fail."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from test_renamed_profile import ROOT, function

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--baseline',action='store_true'); parser.add_argument('--clear-baseline',action='store_true'); parser.add_argument('--completion-baseline',action='store_true'); args=parser.parse_args()
    def read(rel):
        return subprocess.check_output(['git','show',('ee3a0a1' if args.baseline else '2db1f63')+':'+rel],cwd=ROOT,encoding='utf-8') if (args.baseline or args.clear_baseline or args.completion_baseline) else (ROOT/rel).read_text(encoding='utf-8')
    s=read('src/coop-plugin/store.cpp'); upload=read('src/coop-plugin/ownupload.cpp')
    fixture=(ROOT/'tools/renamed_profile_regression.cpp').read_text().replace('#include <fstream>','#include <fstream>\n#include \"preload.h\"')
    at=s.index('static std::string OwnStoreFindByRecordedId(')
    fixture=fixture.replace('PRODUCTION_NOTICE', next(line for line in s.splitlines() if line.startswith('void ProfileNotice(')))
    fixture=fixture.replace('PRODUCTION_FIND_DECL',s[at:s.index(';',at)+1])
    for marker,sig in [('PRODUCTION_FIND_BY_ID','static std::string OwnStoreFindById('),('PRODUCTION_FIND_RECORDED','static std::string OwnStoreFindByRecordedId('),('PRODUCTION_ELSEWHERE','static std::string OwnStoreByIdElsewhere('),('PRODUCTION_WANT','std::string OwnAutoStoreWant()'),('PRODUCTION_LOAD_REFUSAL','int OwnStoreLookupLoadRefused()')]:
        fixture=fixture.replace(marker,function(s,sig))
    fault_adapter=r'''
bool injectBadRead=false,injectEnumError=false;
class InjectedInput : public std::ifstream {
public:
    InjectedInput(const wchar_t* path,std::ios_base::openmode mode):std::ifstream(path,mode) {}
    std::istream& read(char* p,std::streamsize n) { std::ifstream::read(p,n); if(injectBadRead) setstate(std::ios_base::badbit); return *this; }
};
BOOL LookupNext(HANDLE h,U8FindData* fd) { if(injectEnumError) {SetLastError(ERROR_ACCESS_DENIED); return FALSE;} return U8FindNextFile(h,fd); }
'''
    marker='static std::string OwnStoreFindByRecordedId('
    pos=fixture.index(marker)
    fixture=fixture[:pos]+fault_adapter+fixture[pos:]
    fixture=fixture.replace('std::ifstream f(U8W(ip.c_str()).c_str(), std::ios::binary);','InjectedInput f(U8W(ip.c_str()).c_str(), std::ios::binary);')
    fixture=fixture.replace('U8FindNextFile(h, &fd)','LookupNext(h, &fd)')
    state=r'''
std::string g_ownStoreLookupFailedFor;
int takeStarts=0;
cooppre::PreState g_pre;
int g_preNgGatePassed=0,g_preNgHeldSaid=0,g_preNgLetGoOwed=0;
bool g_preHolding=false; unsigned g_preFirstAskMs=0,g_preNoticeShown=0,g_preDownSince=0;
unsigned g_preTestAskFrom=0,g_preTestEndFrom=0,g_preTestAskDone=0,g_preTestEndDone=0,g_preTestMidFrom=0,g_preTestMidDone=0,g_preTestCutEnd=0;
std::vector<std::string> g_preTestMidKeys; std::vector<int> g_preTestWantSizes;
long long g_preAbandoned=0; int g_preVerdictPending=0,settleDrops=0;
void PreloadLinkTrouble(DWORD,bool) {}
void PreloadProgressClear(const char*) {}
void AfSettleDrop(const char*) {++settleDrops;}
bool declineClear=false; const unsigned kSaveRequestCodeOff=0xA0; const int kSaveRequestNone=0;
bool Plaus(const void* p) {return p!=0 && !declineClear;}
enum {kTkNone=0,kTkDone=1,kTkBusy=2};
struct TakeSt { int phase; long linkGen; std::string store; struct Idx {unsigned status; Idx():status(0) {}} idx; TakeSt():phase(kTkNone),linkGen(0) {} };
TakeSt g_tk; long long g_tkNotOpen=0;
bool g_tkDoneValid=false,g_tkDoneRefused=false; long g_tkDoneGen=0; std::string g_tkDoneStore;

void OwnAutoStoreBeforeLoad() {
    std::string want=OwnAutoStoreWant();
    if(coopown::AutoStoreOpenWanted(fixtureRecords==1,fixtureRedirect,false,want,g_ownStoreName,g_ownStoreAuto!=0)) {
        unsigned long long seq=0; int bad=0;
        if(OwnStoreOpen(fixtureTop+"\\"+want,&seq,&bad)) g_ownStoreName=want;
    }
}
'''
    lookup=''
    if not args.baseline:
        for sig in ['std::string OwnStoreLookupTarget()','void OwnStoreLookupLoadGone()','void OwnStoreLookupFailForLoad()']:
            lookup+=function(s,sig)+'\n'
        # State/helper declarations must precede readiness/refusal use, just as in the real TU.
        fixture=fixture.replace('PRODUCTION_LOAD_REFUSAL', '')
    # Insert state before the refusal helper: it may use request state on the fixed path.
    marker='int OwnStoreLookupLoadRefused()\n{'
    at=fixture.index(marker)
    fixture=fixture[:at]+state+lookup+fixture[at:]
    readiness=function(s,'int OwnTakeStoreReady(')
    prefix=upload[upload.index('int OwnTakeHold(long linkGen)\n{'):upload.index('\n    UpSyncStore();',upload.index('int OwnTakeHold(long linkGen)\n{'))]
    functions=function(upload,'bool OwnTakeDoneFor(')+'\n'+function(s,'bool OwnTakeDirIs(')+'\n'+readiness+'\n'+prefix+'\n    ++takeStarts; return 1;\n}\n'+function(upload,'void OwnTakeLoadGone()')+'\n'+function(s,'void PreloadNoRequest()')+'\n'+function(s,'int ClearSaveRequestCodePod(')+('\nint ClearLoadRequestCode(void* p) { return ClearSaveRequestCodePod(p); }' if args.baseline else '\n'+function(s,'int ClearLoadRequestCode('))
    fixture=fixture.replace('LIFECYCLE_FUNCTIONS',functions)
    case=(ROOT/'tools/profile_take_lifecycle_cases.inc').read_text()
    fixture=fixture.replace('LIFECYCLE_CASE',case).replace('CURRENT_LOCK_CHECK','').replace('CURRENT_RETRY_CHECK','')
    fixture=fixture.replace('../src/coop-plugin/ownstore.cpp',str(ROOT/'src/coop-plugin/ownstore.cpp').replace('\\','/'))
    if not args.baseline:
        no_request=function(s,'void PreloadNoRequest()')
        assert no_request.index('OwnTakeLoadGone()')<no_request.index('if (g_pre.phase == cooppre::kPhIdle)')
        gate=function(s,'int ProfileLoadGate(')
        assert gate.index('ResetCarryEndIfSaved(')<gate.index('OwnStoreLookupLoadRefused()')<gate.index('ProfileResetImportPass(')
        pump=function(s,'void SaveRequestPumpBody(')
        assert 'if (reqCode == kSaveRequestNone)' in pump and 'PreloadNoRequest();' in pump
        assert 'cooppre::PreNewGameGateAsk(ngHold)' in pump
        assert 'ClearLoadRequestCode(self)' in pump
        clear=function(s,'int ClearLoadRequestCode(')
        if not (args.clear_baseline or args.completion_baseline): assert 'if (result == 1) coop::PreloadNoRequest();' in clear
        assert pump.index('impHold = PreloadHoldsTitleLoad()')<pump.index('ProfileLoadGate(reqCode')
    output=ROOT/'build/validation'; output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='take-lifecycle-',dir=output) as name:
        temp=Path(name); (temp/'fixture.cpp').write_text(fixture)
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp "%SW_TEST_REPO%\\src\\common\\cfgtext.cpp" "%SW_TEST_REPO%\\src\\common\\storemeta.cpp" "%SW_TEST_REPO%\\src\\common\\fileprobe.cpp" "%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Fefixture.exe /link shell32.lib\n')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        modes=['unlock-race'] if args.baseline else ['request-clear-success'] if args.clear_baseline else ['prior-completion'] if args.completion_baseline else ['unlock-race','known-store-race','failed-clear','cancel-retry','busy-cancel','refused-cancel','target-world','target-id','target-profile','target-folder','records-off','no-profile','test-store','disable-after-failure','newgame-held','import-held','bad-read','enum-error','mixed-unreadable','request-clear-declined','request-clear-fault','request-clear-success','auto-store-drain','request-clear-inflight','prior-completion']
        for mode in modes:
            result=subprocess.run([str(temp/'fixture.exe'),str(temp/mode),mode],cwd=temp)
            if result.returncode!=(1 if (args.baseline or args.clear_baseline or args.completion_baseline) else 0): raise SystemExit('unexpected lifecycle outcome: '+mode)
    print('EXPECTED BASELINE UNLOCK-RACE FAILURE' if args.baseline else 'EXPECTED BASELINE RAPID-RETRY PRELOAD FAILURE' if args.clear_baseline else 'EXPECTED BASELINE STALE TAKE COMPLETION FAILURE' if args.completion_baseline else 'PASS 25 production take/refusal lifecycle scenarios')
if __name__=='__main__': main()
