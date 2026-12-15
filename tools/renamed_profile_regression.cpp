// S02 renamed-world lookup: actual selection functions, ownstore and Win32 files.
#include "../src/coop-plugin/ownstore.cpp"
#include "worlddir.h"
#include "worldreset.h"
#include "profiles.h"
#include <fstream>
#include <stdio.h>
void DebugLog(const std::string&) {}
void DebugLog(const char*) {}
void ErrorLog(const std::string&) {}
namespace coop {
std::string fixtureTop, fixtureWorld="new-title", fixtureId="stable-world-id";
std::string g_profSaveFolder="disposable-save", g_profPickedId="fixture-profile", g_ownStoreById, g_ownStoreName;
std::vector<std::string> g_profIdWorldNames;
bool g_ownStoreLookupUnreadable=false; int g_loadRefuseQuiet=0; std::string g_loadRefuseLine;
int fixtureRecords=1, g_ownStoreAuto=1; bool fixtureRedirect=true;
int ConfigOwnSave() { return fixtureRecords; }
long long g_ownStoreLegacyKept=0,g_ownStoreRenamedLegacy=0,g_ownStoreByIdElsewhere=0;
std::string N(long long n) { char b[32]; std::sprintf(b,"%lld",n); return b; }
bool SaveRedirectWanted() { return fixtureRedirect; }
void ResetCarryRekey() {}
std::string ConfigWorldKey() { return fixtureWorld; }
const std::string& HeldWorldId() { return fixtureId; }
bool HeldWorldUpgraded() { return false; }
std::string OwnStoresTop() { return fixtureTop; }
std::string SaveRootDefault() { return fixtureTop+"\\saves"; }
std::string JoinPathA(const std::string& a,const std::string& b) { return a+"\\"+b; }
bool DirExistsA(const std::string& path) { DWORD a=U8GetFileAttributes(path.c_str()); return a!=INVALID_FILE_ATTRIBUTES && (a&FILE_ATTRIBUTE_DIRECTORY)!=0; }
bool ReadFileBytes(const std::string& path,std::vector<char>* out) { return ReadAll(path,out); }
PRODUCTION_FIND_DECL
PRODUCTION_FIND_BY_ID
PRODUCTION_FIND_RECORDED
PRODUCTION_ELSEWHERE
PRODUCTION_WANT
std::string g_profNotice; long long g_profNoticeSeq=0;
PRODUCTION_NOTICE
PRODUCTION_LOAD_REFUSAL
LIFECYCLE_FUNCTIONS
}
#define CHECK(x) do { if(!(x)) { printf("FAIL line %d: %s (winerr %lu)\n",__LINE__,#x,GetLastError()); return 1; } } while(0)
int main(int argc,char** argv) {
    if(argc!=3) return 2;
    using namespace coop;
    fixtureTop=argv[1]; const std::string mode=argv[2], old="mp-old-title-existing";
    const std::string named=coopown::PlayerStoreName(fixtureWorld,g_profPickedId,fixtureId);
    CHECK(MakeDirs(fixtureTop));
    if(mode=="absent") { CHECK(OwnAutoStoreWant()==named); CHECK(!DirExistsA(fixtureTop+"\\"+named)); puts("PASS genuinely absent store keeps existing fallback"); return 0; }
    const std::string path=fixtureTop+"\\"+old, index=path+"\\"+coopown::IndexFile();
    CHECK(MakeDirs(path));
    const std::string profile=mode=="foreign-profile"?"another-profile":g_profPickedId;
    const std::string id=mode=="foreign-world"?"another-world-id":fixtureId;
    std::string body=coopown::IndexHeadText("old-title",profile,id);
    CHECK(WriteAllFlushed(index,body.data(),body.size()));
    OwnCsInit(); OwnStoreSetIdentity("old-title",profile,id);
    OwnJob original; original.bytes.assign(128,'P'); original.crc=coopstore::Crc32(&original.bytes[0],original.bytes.size()); original.seq=17; original.chars=1; original.writtenAt=1;
    const std::string recordKey=coopown::SquadKey("Disposable_0");
    CommitOne(path,recordKey,original);
    std::vector<char> originalIndex; CHECK(ReadAll(index,&originalIndex)); body.assign(originalIndex.begin(),originalIndex.end());
    HANDLE held=INVALID_HANDLE_VALUE;
    if(mode=="locked-retry" || mode=="locked-shadow") {
        held=U8CreateFile(index.c_str(),GENERIC_READ,0,0,OPEN_EXISTING,0,0); CHECK(held!=INVALID_HANDLE_VALUE);
    }
    if(mode=="current-name") CHECK(MakeDirs(fixtureTop+"\\"+named));
LIFECYCLE_CASE
    const std::string first=OwnAutoStoreWant();
    if(held!=INVALID_HANDLE_VALUE) {
        printf("first lookup selected: %s\n",first.c_str());
CURRENT_LOCK_CHECK
        if(mode=="locked-shadow" && !first.empty()) {
            OwnStoreSetIdentity(fixtureWorld,g_profPickedId,fixtureId);
            unsigned long long seq=0; int bad=0;
            CHECK(OwnStoreOpen(fixtureTop+"\\"+first,&seq,&bad));
            printf("automatic open created fallback folder: %s\n",DirExistsA(fixtureTop+"\\"+named)?"yes":"no");
        }
        CloseHandle(held);
        const std::string direct=OwnStoreFindByRecordedId(fixtureTop,fixtureId,g_profPickedId);
        printf("direct scanner after unlock: %s\n",direct.c_str()); CHECK(direct==old);
        const std::string after=OwnAutoStoreWant();
        printf("after unlock selected: %s; expected: %s\n",after.c_str(),old.c_str());
        std::vector<char> unchanged; CHECK(ReadAll(index,&unchanged) && std::string(unchanged.begin(),unchanged.end())==body);
        std::vector<char> saved; CHECK(ReadAll(Join(path,coopown::RecFile(recordKey)),&saved) && saved==original.bytes);
        CHECK(after==old);
CURRENT_RETRY_CHECK
        puts("PASS renamed profile recognized after unlock; original index unchanged"); return 0;
    }
    if(mode=="foreign-profile" || mode=="foreign-world" || mode=="current-name") CHECK(first==named);
    else CHECK(first==old);
    std::vector<char> unchanged; CHECK(ReadAll(index,&unchanged) && std::string(unchanged.begin(),unchanged.end())==body);
    puts("PASS accessible matching/foreign identity control; original index unchanged"); return 0;
}
