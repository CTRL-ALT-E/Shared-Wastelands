"""S02 production renamed-store selection with real index locks and disposable directories.
--baseline freezes selection functions at ed67437 and expects two retry failures.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]
def function(s,signature):
    start=s.index(signature)
    while ';' in s[start:s.index('\n{',start)]:
        start=s.index(signature,start+len(signature))
    return s[start:s.index('\n}',start)+2]
def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--baseline',action='store_true'); args=parser.parse_args()
    s=(subprocess.check_output(['git','show','ed67437:src/coop-plugin/store.cpp'],cwd=ROOT,encoding='utf-8') if args.baseline else (ROOT/'src/coop-plugin/store.cpp').read_text(encoding='utf-8'))
    fixture=(ROOT/'tools/renamed_profile_regression.cpp').read_text()
    fixture=fixture.replace('LIFECYCLE_FUNCTIONS','').replace('LIFECYCLE_CASE','')
    decl=s.index('static std::string OwnStoreFindByRecordedId(')
    fixture=fixture.replace('PRODUCTION_NOTICE', next(line for line in s.splitlines() if line.startswith('void ProfileNotice(')))
    fixture=fixture.replace('PRODUCTION_FIND_DECL',s[decl:s.index(';',decl)+1])
    lookup='' if args.baseline else 'std::string g_ownStoreLookupFailedFor;\n'+''.join(function(s,sig)+'\n' for sig in ['std::string OwnStoreLookupTarget()','void OwnStoreLookupLoadGone()','void OwnStoreLookupFailForLoad()'])+function(s,'int OwnStoreLookupLoadRefused()')
    fixture=fixture.replace('PRODUCTION_LOAD_REFUSAL',lookup)
    fixture=fixture.replace('CURRENT_LOCK_CHECK','' if args.baseline else '        CHECK(first.empty() && g_ownStoreLookupUnreadable); CHECK(!coopown::AutoStoreOpenWanted(true,true,false,first,"",true)); CHECK(OwnStoreLookupLoadRefused()==1 && g_loadRefuseLine.find("profile index")!=std::string::npos);')
    fixture=fixture.replace('CURRENT_RETRY_CHECK','' if args.baseline else '        CHECK(!DirExistsA(fixtureTop+"\\\\"+named)); CHECK(OwnStoreLookupLoadRefused()==1); OwnStoreLookupLoadGone(); CHECK(OwnStoreLookupLoadRefused()==0);')
    if not args.baseline:
        assert 'if (OwnStoreLookupLoadRefused() != 0) return 1;' in s
    for marker,signature in [('PRODUCTION_FIND_BY_ID','static std::string OwnStoreFindById('),('PRODUCTION_FIND_RECORDED','static std::string OwnStoreFindByRecordedId('),('PRODUCTION_ELSEWHERE','static std::string OwnStoreByIdElsewhere('),('PRODUCTION_WANT','std::string OwnAutoStoreWant()')]:
        fixture=fixture.replace(marker,function(s,signature))
    fixture=fixture.replace('../src/coop-plugin/ownstore.cpp',str(ROOT/'src/coop-plugin/ownstore.cpp').replace('\\','/'))
    output=ROOT/'build/validation'; output.mkdir(parents=True,exist_ok=True)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='renamed-profile-',dir=output) as name:
        temp=Path(name); (temp/'fixture.cpp').write_text(fixture,encoding='utf-8')
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp "%SW_TEST_REPO%\\src\\common\\cfgtext.cpp" "%SW_TEST_REPO%\\src\\common\\storemeta.cpp" "%SW_TEST_REPO%\\src\\common\\fileprobe.cpp" "%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Fefixture.exe /link shell32.lib\n',encoding='ascii')
        subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        for mode in ['absent','accessible','foreign-profile','foreign-world','current-name','locked-retry','locked-shadow']:
            p=subprocess.run([str(temp/'fixture.exe'),str(temp/mode),mode],cwd=temp,capture_output=True,text=True)
            print(mode+': exit '+str(p.returncode)+'\n'+p.stdout,end='')
            rows.append({'case':mode,'exit':p.returncode,'output':p.stdout})
    (output/('renamed-profile-baseline.json' if args.baseline else 'renamed-profile-current.json')).write_text(json.dumps(rows,indent=2)+'\n')
    expected=[0,0,0,0,0,1,1] if args.baseline else [0]*7
    if [r['exit'] for r in rows]!=expected: raise SystemExit('FAIL unexpected scenario outcomes')
    print('EXPECTED BASELINE FAILURES REPRODUCED' if args.baseline else 'PASS all 7 production renamed-store scenarios')
if __name__=='__main__': main()
