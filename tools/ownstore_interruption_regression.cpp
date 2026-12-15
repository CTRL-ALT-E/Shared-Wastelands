// Offline real-Windows commit/rename/readback regression. Includes the production disk half.
#include "../src/coop-plugin/ownstore.cpp"
#include <stdio.h>
void DebugLog(const std::string&) {}
void ErrorLog(const std::string&) {}
namespace coop {
bool ReadFileBytes(const std::string& path,std::vector<char>* out) { return ReadAll(path,out); }
bool ReplayIndexed(const std::string& sdir,const std::string& key,const coopown::IndexLine& l,std::vector<char>* bytes) {
    std::vector<char> b;
RESTORE_READ
    if(ok) bytes->swap(b);
    return ok;
}
}
#define CHECK(x) do { if(!(x)) { printf("FAIL line %d: %s (winerr %lu)\n",__LINE__,#x,GetLastError()); return 1; } } while(0)
int main(int argc,char** argv) {
    if(argc!=2 && argc!=3) return 2;
    using namespace coop;
    const std::string dir=argv[1], key=coopown::SquadKey("Disposable_0");
    OwnCsInit(); g_ownIdWorld="disposable"; g_ownIdProfile="fixture"; g_ownIdWorldId="fixture-id";
    OwnJob a; a.bytes.assign(128,'A'); a.crc=coopstore::Crc32(&a.bytes[0],a.bytes.size()); a.seq=1; a.writtenAt=1; a.chars=1;
    CommitOne(dir,key,a);
    CHECK(g_ownIndex[key].seq==1 && g_osCommitted==1);
    std::vector<char> restored;
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==a.bytes);
    const std::string index=Join(dir,coopown::IndexFile());
    HANDLE held=U8CreateFile(index.c_str(),GENERIC_READ,FILE_SHARE_READ,0,OPEN_EXISTING,0,0);
    CHECK(held!=INVALID_HANDLE_VALUE);
    OwnJob b=a; b.bytes.assign(256,'B'); b.crc=coopstore::Crc32(&b.bytes[0],b.bytes.size()); b.seq=2;
    CommitOne(dir,key,b);
    CHECK(g_osIndexFail==1 && g_ownIndex[key].seq==1 && g_osCommitted==1);
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==a.bytes);
    // Repeated failed attempts must keep the indexed previous copy, not rotate the uncommitted live copy over it.
    OwnJob c=b; c.bytes.assign(64,'C'); c.crc=coopstore::Crc32(&c.bytes[0],c.bytes.size()); c.seq=3;
    CommitOne(dir,key,c);
    CHECK(g_osIndexFail==2 && g_ownIndex[key].seq==1);
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==a.bytes);
    CloseHandle(held);
    // The actual production reopen must adopt disk's committed index, not the uncommitted live file.
    unsigned long long maxSeq=0; int bad=0;
    CHECK(OwnStoreOpen(dir,&maxSeq,&bad) && maxSeq==1 && bad==0);
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==a.bytes);
    CommitOne(dir,key,c);
    CHECK(g_ownIndex[key].seq==3 && g_osCommitted==2);
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==c.bytes);
    // Holding the live file must refuse publication, preserve its index and retry after unlock.
    held=U8CreateFile(Join(dir,coopown::RecFile(key)).c_str(),GENERIC_READ,0,0,OPEN_EXISTING,0,0);
    CHECK(held!=INVALID_HANDLE_VALUE);
    b.seq=4; CommitOne(dir,key,b);
    CHECK(g_osWriteFail==1 && g_ownIndex[key].seq==3 && g_osCommitted==2);
    CloseHandle(held);
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==c.bytes);
    CommitOne(dir,key,b);
    CHECK(g_ownIndex[key].seq==4 && g_osCommitted==3);
    CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==b.bytes);
    // Same-profile reconnect/replay must preserve one key and exact payload, including inventory bytes.
    std::vector<char> payload=b.bytes;
    if(argc==3) CHECK(ReadAll(argv[2],&payload) && !payload.empty());
    for(unsigned cycle=0;cycle<20;++cycle) {
        CHECK(OwnStoreOpen(dir,&maxSeq,&bad) && bad==0);
        OwnJob replay=b; replay.bytes=payload; replay.crc=coopstore::Crc32(&payload[0],payload.size()); replay.seq=maxSeq+1;
        CommitOne(dir,key,replay);
        CHECK(g_ownIndex.size()==1 && g_ownIndex[key].seq==replay.seq);
        CHECK(ReplayIndexed(dir,key,g_ownIndex[key],&restored) && restored==payload);
        std::vector<char> prev; CHECK(ReadAll(Join(dir,coopown::PrevFile(key)),&prev));
        if(cycle>0) CHECK(prev==payload);
    }
    puts("PASS 20 production reopen/write/replay cycles: one stable record identity, exact payload conservation, indexed live and previous copies");
    puts("PASS real production ownstore: repeated index-lock interruption, indexed previous replay, actual reopen, unlock retry, live-lock refusal/retry; no recovery copies pruned");
    return 0;
}
