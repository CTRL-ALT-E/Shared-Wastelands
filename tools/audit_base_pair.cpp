// Read-only check for two stopped test profiles. Compare explicit tracked keys only.
// Usage: audit_base_pair.exe OWNER_DIR PEER_DIR OWNER_SLOT KEY [KEY...]
#include "../src/common/ownrec.h"
#include "../src/common/buildwire.h"
#include <fstream>
#include <sstream>
#include <iostream>
using namespace std;
using namespace coopbuild;

struct Snapshot {
    string worldId, profile;
    map<string,coopown::BuildRow> rows;
    bool load(const string& dir) {
        ifstream index((dir+"/own.index").c_str()), rec((dir+"/pp.build.rec").c_str(),ios::binary);
        string world, header, identity, line;
        if (!getline(index,header) || !getline(index,identity) ||
            !coopown::IndexHeadRead(header+"\n"+identity+"\n",&world,&profile,&worldId) ||
            profile.empty() || worldId.empty() || !rec) return false;
        coopown::IndexLine entry;
        int count=0;
        while (getline(index,line)) {
            coopown::IndexLine row;
            if (coopown::ParseIndexLine(line,&row) && row.key=="pp.build") { entry=row; ++count; }
        }
        if (!index.eof() || count!=1 || entry.len<=0 || entry.len>64*1024*1024) return false;
        vector<char> bytes((size_t)entry.len);
        if (!rec.read(&bytes[0],(streamsize)bytes.size()) || rec.peek()!=EOF || rec.bad() ||
            coopstore::Crc32(&bytes[0],bytes.size())!=entry.crc) return false;
        vector<coopown::BuildRow> decoded;
        if (!coopown::DecodeBuildRec(bytes,&decoded)) return false;
        for (size_t i=0;i<decoded.size();++i) rows.insert(make_pair(decoded[i].key,decoded[i]));
        return true;
    }
};

static bool paired(const Snapshot& owner,const Snapshot& peer,int slot,const string& key) {
    const string copy=BuildCopyRowKey(key);
    if (!owner.rows.count(key) || !peer.rows.count(copy) || peer.rows.count(key)) return false;
    const coopown::BuildRow& a=owner.rows.find(key)->second;
    const coopown::BuildRow& b=peer.rows.find(copy)->second;
    BuildMsg place,state;
    BuildCopyRec mirror;
    bool valid=DecodeBuildSaved(a.place.data(),a.place.size(),&place)==kBuildDecodeOk &&
        DecodeBuildSaved(a.state.data(),a.state.size(),&state)==kBuildDecodeOk &&
        place.kind==kBuildPlace && state.kind==kBuildState && place.key==key && state.key==key &&
        state.complete && !state.destroyed && BuildCopyRowRead(b.key,b.place,b.state,&mirror) &&
        mirror.key==key && !mirror.removed && mirror.slot==slot &&
        mirror.sid==place.sid;
    if (!valid) return false;
    cout<<"owner placement nonce="<<place.nonce<<" floor="<<place.floor
        <<" pos=("<<place.pos[0]<<","<<place.pos[1]<<","<<place.pos[2]<<")\n";
    if (mirror.nonce!=place.nonce) cout<<"peer nonce="<<mirror.nonce<<"\n";
    if (mirror.hostKey!=place.hostKey) cout<<"parent on owner '"<<place.hostKey<<"' peer '"<<mirror.hostKey<<"'\n";
    return mirror.hostKey==place.hostKey && mirror.nonce==place.nonce &&
        mirror.floor==place.floor && mirror.outside==place.outside && mirror.hostForm==place.hostForm;
}

int main(int argc,char** argv) {
    if (argc<5) { cerr<<"usage: audit_base_pair OWNER_DIR PEER_DIR OWNER_SLOT KEY [KEY...]\n"; return 2; }
    int slot=-1;
    istringstream arg(argv[3]);
    if (!(arg>>slot) || !arg.eof() || slot<0 || slot>kBuildOwnerSlotMax) return 2;
    Snapshot owner,peer;
    if (!owner.load(argv[1]) || !peer.load(argv[2])) {
        cerr<<"Cannot verify current building records against both indices. Check stopped fixture.\n"; return 2;
    }
    if (owner.worldId!=peer.worldId || owner.profile==peer.profile) {
        cerr<<"Expected different profiles in the same world.\n"; return 2;
    }
    int failed=0;
    for (int i=4;i<argc;++i) {
        bool ok=paired(owner,peer,slot,argv[i]);
        cout<<(ok?"PASS":"MISMATCH")<<" owner and saved peer copy: "<<argv[i]<<"\n";
        if (!ok) ++failed;
    }
    return failed?1:0;
}
