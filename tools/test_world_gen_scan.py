"""Compile the production generation scan against scripted save keys with v100.
--baseline uses the committed pre-fix implementation and must fail the mixed-world case.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    source = (ROOT / "src/coop-plugin/store.cpp").read_text(encoding="utf-8")
    if "--baseline" in sys.argv:
        source = subprocess.check_output(["git", "-c", "safe.directory=" + str(ROOT), "show",
                                         "6d38757:src/coop-plugin/store.cpp"], cwd=ROOT, text=True, encoding="utf-8")
    start = source.index("void WorldGenScanKeys()\n{")
    scan = source[start:source.index("\n}", start) + 2]
    code = r'''
#include <windows.h>
#include <string>
#include <map>
#include <sstream>
#include <stdio.h>
#include "profiles.h"
#include "restoreguard.h"
struct Key { std::string name, profile, id; unsigned gen; unsigned long long seq, mtime; };
std::map<std::string,Key> keys;
std::string held="1000000000-aaaaaaaa", world="Solo Lab", profile="person.1";
bool upgraded=false;
std::string g_wgScannedProfile;
unsigned g_wgPendGen=0,g_wgReserved=0,high=0;
unsigned long long g_wgPendSeq=0;
long long g_wgScanAdopted=0;
std::string ProfileForKey(){return profile;}
std::string SaveRootDefault(){return "root";}
std::string ConfigWorldKey(){return world;}
std::string HeldWorldId(){return held;}
bool HeldWorldUpgraded(){return upgraded;}
std::string JoinPathA(const std::string&a,const std::string&b){return a+"/"+b;}
std::vector<coopworld::DirEntry> ListStoreRootEntries(const std::string&){
 std::vector<coopworld::DirEntry> out;
 for(std::map<std::string,Key>::const_iterator i=keys.begin();i!=keys.end();++i)out.push_back(coopworld::DirEntry(i->first,true));
 return out;
}
bool ReadWorldKeyFile(const std::string&dir,std::string*k,std::string*p,restoreguard::SaveStamp*s,std::string*id){
 std::string slot=dir.substr(5);if(!keys.count(slot))return false;
 const Key& q=keys[slot];*k=q.name;*p=q.profile;*id=q.id;s->hasGen=q.gen!=0;s->gen=q.gen;s->seq=q.seq;return true;
}
BOOL U8GetFileAttributesEx(const char*path,GET_FILEEX_INFO_LEVELS,void*out){
 std::string slot(path);slot=slot.substr(5,slot.size()-5-11);
 if(!keys.count(slot))return FALSE;
 WIN32_FILE_ATTRIBUTE_DATA* fa=(WIN32_FILE_ATTRIBUTE_DATA*)out;
 fa->ftLastWriteTime.dwLowDateTime=(DWORD)keys[slot].mtime;
 fa->ftLastWriteTime.dwHighDateTime=(DWORD)(keys[slot].mtime>>32);return TRUE;
}
void WorldGenNoteGen(unsigned g){if(g>high)high=g;}
std::string N(long long n){std::ostringstream s;s<<n;return s.str();}
void DebugLog(const std::string&){}
SCAN
void add(const char*slot,const char*name,const char*id,unsigned gen,const char*person="person.1",long long when=1000000000LL){
 Key k;k.name=name;k.id=id;k.gen=gen;k.profile=person;k.seq=gen*10ULL;k.mtime=116444736000000000ULL+when*10000000ULL;keys[slot]=k;
}
void clear(){keys.clear();g_wgPendGen=g_wgReserved=high=0;g_wgPendSeq=0;}
#define CHECK(x) do{if(!(x)){printf("FAIL line %d: %s (adopted %u)\n",__LINE__,#x,g_wgPendGen);return 1;}}while(0)
int main(){
 add("A","Solo Lab",held.c_str(),4);
 add("B","Solo Lab","1000000001-bbbbbbbb",99);
 WorldGenScanKeys();CHECK(g_wgPendGen==4 && g_wgPendSeq==40 && high==4 && g_wgReserved==4);
 add("renamed","Old Name",held.c_str(),6);WorldGenScanKeys();CHECK(g_wgPendGen==6 && g_wgPendSeq==60);
 add("other-profile","Solo Lab",held.c_str(),200,"person.2");WorldGenScanKeys();CHECK(g_wgPendGen==6);
 clear();add("legacy","Solo Lab","",20);WorldGenScanKeys();CHECK(g_wgPendGen==0);
 upgraded=true;WorldGenScanKeys();CHECK(g_wgPendGen==20);
 clear();add("old-legacy","Solo Lab","",30,"person.1",1);WorldGenScanKeys();CHECK(g_wgPendGen==0);
 clear();held="";upgraded=false;add("legacy","Solo Lab","",3);WorldGenScanKeys();CHECK(g_wgPendGen==3);
 clear();held="1000000000-aaaaaaaa";add("unstamped","Solo Lab",held.c_str(),0);WorldGenScanKeys();CHECK(g_wgPendGen==0);
 puts("PASS: production generation scan isolates world IDs, renamed worlds, profiles, legacy policy and absent stamps");
}
'''.replace("SCAN", scan)
    with tempfile.TemporaryDirectory(prefix="sw-world-scan-") as folder:
        folder=Path(folder)
        (folder / "fixture.cpp").write_text(code,encoding="utf-8")
        (folder / "compile.bat").write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /EHsc /O2 /MD /I"%SW_TEST_REPO%\\src\\common" fixture.cpp "%SW_TEST_REPO%\\src\\common\\cfgtext.cpp" /Fefixture.exe\n',encoding="ascii")
        subprocess.run(["cmd","/d","/c","compile.bat"],cwd=folder,env=dict(os.environ,SW_TEST_REPO=str(ROOT)),check=True)
        subprocess.run([str(folder / "fixture.exe")],cwd=folder,check=True)

if __name__=="__main__":main()
