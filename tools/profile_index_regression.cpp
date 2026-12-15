// Offline S02: real disk store open plus production index recognition, no engine.
#include "../src/coop-plugin/ownstore.cpp"
#include <stdio.h>
void DebugLog(const std::string&) {}
void ErrorLog(const std::string&) {}
namespace coop {
int failReadAfter=-1;
bool ReadFileBytes(const std::string& path,std::vector<char>* out) {
    bool read=ReadAll(path,out);
    if(read && failReadAfter>=0) { if(out->size()>(size_t)failReadAfter) out->resize((size_t)failReadAfter); return false; }
    return read;
}
PRODUCTION_READ_INDEX
PRODUCTION_INDEX_VERDICT
int Recognize(const std::string& dir,const std::string& world,const std::string& profile) {
    std::vector<coopown::IndexLine> lines;
    bool head=false; std::string hw,hp; size_t bytes=0;
    bool read=OwnReadIndexLines(dir,&lines,&head,&hw,&hp,&bytes);
    return OwnStoreIndexVerdict(dir,read,bytes,head,head && coopown::IdentityMatchesWorld(hw,hp,world,profile,false));
}
}
#define CHECK(x) do { if(!(x)) { printf("FAIL line %d: %s (winerr %lu)\n",__LINE__,#x,GetLastError()); return 1; } } while(0)
int main(int argc,char** argv) {
    if(argc!=2) return 2;
    using namespace coop;
    const std::string root=argv[1], dir=root+"\\known", cutDir=root+"\\cuts";
    CHECK(MakeDirs(dir) && MakeDirs(cutDir));
    OwnCsInit(); OwnStoreSetIdentity("fixture-world","fixture-profile","stable-world-id");
    OwnJob job; job.bytes.assign(128,'A'); job.crc=coopstore::Crc32(&job.bytes[0],job.bytes.size()); job.seq=17; job.chars=1; job.writtenAt=1;
    const std::string key=coopown::SquadKey("Disposable_0");
    CommitOne(dir,key,job);
    const std::string index=Join(dir,coopown::IndexFile());
    std::vector<char> before,after; CHECK(ReadAll(index,&before));
    CHECK(Recognize(dir,"fixture-world","fixture-profile")==coopown::kIdxOk);
    CHECK(Recognize(dir,"fixture-world","foreign-profile")==coopown::kIdxOtherWorld);
    CHECK(Recognize(dir,"foreign-world","fixture-profile")==coopown::kIdxOtherWorld);
    // A real Windows sharing violation must neither become 'new profile' nor erase the committed index.
    HANDLE held=U8CreateFile(index.c_str(),GENERIC_READ,0,0,OPEN_EXISTING,0,0);
    CHECK(held!=INVALID_HANDLE_VALUE);
    CHECK(Recognize(dir,"fixture-world","fixture-profile")==coopown::kIdxUnreadable);
    unsigned long long seq=99; int bad=99; bool indexHeld=false;
    CHECK(!OwnStoreOpen(dir,&seq,&bad,&indexHeld) && indexHeld && seq==0 && bad==0);
    CHECK(g_ownIndex.size()==1 && g_ownIndex[key].seq==17);
    CloseHandle(held);
    CHECK(ReadAll(index,&after) && after==before);
    CHECK(OwnStoreOpen(dir,&seq,&bad,&indexHeld) && !indexHeld && seq==17 && bad==0);
    CHECK(Recognize(dir,"fixture-world","fixture-profile")==coopown::kIdxOk);
    // Inject a read that returns partial bytes plus failure. Production recognition must discard those bytes.
    for(int n=0;n<3;++n) {
        failReadAfter=n==0?0:n==1?8:24;
        CHECK(Recognize(dir,"fixture-world","fixture-profile")==coopown::kIdxUnreadable);
        failReadAfter=-1;
        CHECK(Recognize(dir,"fixture-world","fixture-profile")==coopown::kIdxOk);
    }
    CHECK(ReadAll(index,&after) && after==before);
    // Distinguish an unplayed profile from a missing index while a committed record is present.
    CHECK(Recognize(cutDir,"fixture-world","fixture-profile")==coopown::kIdxNoRecords);
    const std::string orphan=Join(cutDir,coopown::RecFile(key));
    CHECK(WriteAllFlushed(orphan,"saved",5));
    CHECK(Recognize(cutDir,"fixture-world","fixture-profile")==coopown::kIdxLost);
    const std::string header=coopown::IndexHeadText("fixture-world","fixture-profile","stable-world-id");
    const size_t firstEnd=header.find('\n');
    for(size_t n=0;n<=header.size();++n) {
        const std::string prefix=header.substr(0,n);
        CHECK(WriteAllFlushed(Join(cutDir,coopown::IndexFile()),prefix.data(),prefix.size()));
        const int result=Recognize(cutDir,"fixture-world","fixture-profile");
        // A complete first identity line without its newline is deliberately accepted by the existing format.
        if(n==0) CHECK(result==coopown::kIdxLost);
        else if(n<firstEnd) CHECK(result==coopown::kIdxNoHead || result==coopown::kIdxOtherWorld);
        else CHECK(result==coopown::kIdxOk);
        CHECK(Recognize(cutDir,"fixture-world","foreign-profile")!=coopown::kIdxOk);
        std::string world,profile,id;
        bool have=coopown::IndexHeadRead(prefix,&world,&profile,&id);
        CHECK(id.empty() || (have && id=="stable-world-id" && n==header.size()));
    }
    CHECK(ReadAll(index,&after) && after==before);
    std::vector<char> recordBytes;
    CHECK(ReadAll(Join(dir,coopown::RecFile(key)),&recordBytes) && recordBytes==job.bytes);
    printf("PASS S02 production recognition: Win32 index-lock refusal/reopen, 3 failed-partial-read retries, foreign world/profile refusal, absent-versus-lost distinction, %u identity-prefix boundaries; original fixture index unchanged\n",(unsigned)(header.size()+1));
    return 0;
}
