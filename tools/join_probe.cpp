// Real server / ENet loopback probe. Only synthetic profiles, never game files.
#include <enet/enet.h>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include "storelink.h"
#include "profiles.h"
#include "joinstage.h"
#include "sendbundle.h"
#include "playermods.h"
using namespace std;
typedef vector<char> Bytes;
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"line %d: %s failed\n",__LINE__,#x); exit(1); } } while(0)
static unsigned port, protocol, live;
static coopmods::ModList mods() {
    coopmods::ModList m;
    m.known=1; m.hash="1111111111111111";
    m.active.push_back("Sand.mod|1|11111111");
    m.active.push_back("Rock.mod|2|22222222");
    return m;
}
struct Client {
    ENetHost *host;
    ENetPeer *peer;
    string id, name;
    bool refused;
    Client(char seed, string n): id(32,seed), name(n), refused(false) {
        host=enet_host_create(NULL,1,2,0,0);
        CHECK(host);
        ENetAddress a;
        CHECK(!enet_address_set_host(&a,"127.0.0.1"));
        a.port=(enet_uint16)port;
        peer=enet_host_connect(host,&a,2,0);
        CHECK(peer);
        ENetEvent e;
        CHECK(enet_host_service(host,&e,6000)>0 && e.type==ENET_EVENT_TYPE_CONNECT);
    }
    ~Client() {
        // Match EnetTransport's graceful shutdown: immediate disconnect drops queued SAVED.
        // On REFUSE the server already starts the disconnect. A simultaneous close can
        // discard its acknowledgement, so service that handshake as the receiver.
        if(!refused) enet_peer_disconnect_later(peer,0);
        ENetEvent e;
        unsigned start=enet_time_get();
        while(peer->state!=ENET_PEER_STATE_DISCONNECTED && enet_time_get()-start<3000) {
            int result=enet_host_service(host,&e,100);
            CHECK(result>=0);
            if(!result) continue;
            if(e.type==ENET_EVENT_TYPE_DISCONNECT) break;
            if(e.type==ENET_EVENT_TYPE_RECEIVE) enet_packet_destroy(e.packet);
        }
        CHECK(peer->state==ENET_PEER_STATE_DISCONNECTED);
        enet_host_destroy(host);
    }
    void sendFrame(int type,const Bytes& b) {
        Bytes f(1,(char)type);
        coopmods::ModPutU32(&f,(unsigned)b.size());
        f.insert(f.end(),b.begin(),b.end());
        CHECK(!enet_peer_send(peer,0,enet_packet_create(&f[0],f.size(),ENET_PACKET_FLAG_RELIABLE)));
        enet_host_flush(host);
    }
    void hello(unsigned profile,const coopmods::ModList& m,int oldStore=0,int oldLive=0) {
        Bytes b;
        coopmods::ModPutStr(&b,name);
        coopmods::ModPutU32(&b,protocol-oldStore);
        coopmods::ModPutStr(&b,"Trial");
        double hours=-1; float speed=-1;
        b.insert(b.end(),(char*)&hours,(char*)&hours+8);
        b.insert(b.end(),(char*)&speed,(char*)&speed+4);
        coopmods::ModPutStr(&b,id);
        coopmods::ModListEncode(m,&b);
        coopmods::ModPutU32(&b,profile);
        coopjoin::HelloTail tail;
        tail.liveProto=live-oldLive; tail.road=coopjoin::kRoadWorld; tail.name=name;
        coopjoin::HelloTailEncode(tail,&b);
        sendFrame(coopbundle::kMsgStoreHello,b);
    }
    Bytes waitFor(unsigned target) {
        ENetEvent e;
        unsigned start=enet_time_get();
        while(enet_time_get()-start<6000) {
            int r=enet_host_service(host,&e,100);
            CHECK(r>=0);
            if(!r) continue;
            CHECK(e.type==ENET_EVENT_TYPE_RECEIVE);
            Bytes b((char*)e.packet->data,(char*)e.packet->data+e.packet->dataLength);
            enet_packet_destroy(e.packet);
            CHECK(b.size()>=5);
            unsigned type=(unsigned char)b[0];
            if(type==45 && b.size()>5 && b[5]==coopprof::kAnsTaken) continue;
            if(type==target) return Bytes(b.begin()+5,b.end());
            CHECK(type!=42 && type!=30 && type!=45);
            if(type==coopbundle::kMsgBundle) {
                vector<coopbundle::Entry> entries;
                CHECK(b.size()>5 && coopbundle::Decode(&b[5],b.size()-5,&entries));
                for(size_t i=0;i<entries.size();++i) {
                    const coopbundle::Entry& v=entries[i];
                    if(v.type==45 && v.len && b[5+v.at]==coopprof::kAnsTaken) continue;
                    if(v.type==target) return Bytes(b.begin()+5+v.at,b.begin()+5+v.at+v.len);
                    CHECK(v.type!=45);
                }
            }
        }
        fprintf(stderr,"timeout waiting for %u\n",target); exit(1);
    }
    coopprof::Answer profiles(int kind) {
        coopprof::Answer a;
        CHECK(coopprof::DecodeAnswer(waitFor(45),&a) && a.answers==kind && a.verdict==coopprof::kOk);
        return a;
    }
    void request(int kind) {
        Bytes b;
        coopprof::EncodeRequest(&b,kind,kind==coopprof::kReqNew?0:1,kind==coopprof::kReqNew?name:"");
        sendFrame(45,b);
    }
    coopstore::StoreWelcome join(const coopmods::ModList& m,bool returning=false) {
        hello(0,m);
        coopprof::Answer a=profiles(coopprof::kAnsList);
        CHECK(a.hasWorld && !a.worldId.empty());
        if(returning) {
            CHECK(a.rows.size()==1 && a.rows[0].num==1 && a.rows[0].name==name && a.rows[0].played);
        } else {
            CHECK(a.rows.empty());
            request(coopprof::kReqNew);
            CHECK(profiles(coopprof::kAnsNew).subject==1);
        }
        hello(1,m);
        coopstore::StoreWelcome w;
        CHECK(coopstore::StoreWelcomeDecode(waitFor(30),&w));
        CHECK(w.person==id && w.worldId==a.worldId && w.hasSlot);
        if(returning) CHECK((int)w.slot==a.rows[0].slot);
        printf("WELCOME %s world=%s slot=%u returning=%d\n",name.c_str(),w.worldId.c_str(),w.slot,returning);
        return w;
    }
};
int main(int argc,char** argv) {
    CHECK(argc==5 && !enet_initialize());
    port=atoi(argv[1]); protocol=atoi(argv[2]); live=atoi(argv[3]);
    Client host('a',"Host");
    coopstore::StoreWelcome h=host.join(mods());
    if(atoi(argv[4])) {
        Client guest('b',"Guest");
        coopmods::ModList m=mods(); reverse(m.active.begin(),m.active.end());
        coopstore::StoreWelcome w=guest.join(m);
        CHECK(w.hasModsWorld && coopmods::ModListSame(w.modsWorld,mods()));
        puts("PASS accepted order difference carries world list");
        return 0;
    }
    for(int i=0;i<5;i++) {
        Client guest('b',"Guest");
        coopmods::ModList m=mods();
        if(i==2) reverse(m.active.begin(),m.active.end());
        if(i==3) m.active[0]="Sand.mod|3|33333333";
        if(i==4) m.active.pop_back();
        guest.hello(0,m,i==0,i==1);
        Bytes b=guest.waitFor(42);
        guest.refused=true;
        unsigned reason=99; size_t at=8;
        CHECK(coopmods::ModGetU32(b,&at,&reason));
        CHECK(reason==(unsigned)(i==0?coopstore::kRefuseProtocol:i==1?coopstore::kRefuseLiveProtocol:coopstore::kRefuseMods));
        if(i>=2) {
            playermods::ModsRefuseTail t;
            CHECK(playermods::ModsRefuseTailDecode(b,&t) && t.haveWorld && coopmods::ModListSame(t.world,mods()));
            const string detail=coopmods::ModDetailPlayerText(coopmods::ModListDiff(t.world,m));
            CHECK(detail.find(i==2?"Load order":i==3?"Different version: Sand.mod":"Missing: Rock.mod")!=string::npos);
            puts(detail.c_str());
        }
        printf("PASS refusal case=%d reason=%u\n",i,reason);
    }
    coopstore::StoreWelcome first;
    {
        Client guest('b',"Guest");
        first=guest.join(mods());
        CHECK(first.worldId==h.worldId && first.slot!=h.slot);
        // Report completion through the real profile protocol. No Kenshi character files are generated.
        guest.request(coopprof::kReqSaved);
    }
    Client back('b',"Guest");
    coopstore::StoreWelcome second=back.join(mods(),true);
    CHECK(first.worldId==second.worldId && first.slot==second.slot);
    host.request(coopprof::kReqSaved);
    puts("PASS corrected retry and saved guest rejoin");
    return 0;
}
