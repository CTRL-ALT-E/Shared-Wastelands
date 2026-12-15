// Read-only audit using production restore and duplicate-report parsers.
#include <fstream>
#include <iostream>
#include <iterator>
#include <set>
#include "ownrec.h"
#include "savesquadforeign.h"
#include "dupsquad.h"
#include "fileprobe.h"
void quoted(const std::string& s) {
    std::cout << '"';
    for (size_t i=0;i<s.size();++i) {
        unsigned char c=(unsigned char)s[i];
        if(c=='"'||c=='\\') std::cout << '\\' << c;
        else if(c<32) { char b[8]; std::sprintf(b,"\\u%04x",(unsigned)c); std::cout<<b; }
        else std::cout<<c;
    }
    std::cout << '"';
}
template<class C> void strings(const C& values) {
    std::cout << '['; bool first=true;
    for(typename C::const_iterator i=values.begin();i!=values.end();++i) {
        if(!first) std::cout<<','; first=false; quoted(*i);
    }
    std::cout << ']';
}
int main(int argc,char** argv) {
    if(argc!=2) return 2;
    std::ifstream list(argv[1]); if(!list) return 3; std::vector<std::string> paths; std::set<std::string> ids;
    for(std::string p;std::getline(list,p);) {
        if(!p.empty() && p[p.size()-1]=='\r') p.erase(p.size()-1);
        paths.push_back(p); size_t slash=p.find_last_of("/\\"); std::string name=p.substr(slash==std::string::npos?0:slash+1);
        if(name.size()>8 && name.substr(name.size()-8)==".platoon") ids.insert(name.substr(0,name.size()-8));
    }
    if(paths.empty()) return 2;
    for(size_t f=0;f<paths.size();++f) {
        coopstore::FileProbe probe=coopstore::ProbeFile(paths[f]);
        if(probe.kind!=coopstore::kFileReadable) return 3;
        std::vector<char> bytes; bytes.swap(probe.bytes); if(bytes.empty()) return 4;
        coopown::GdcScanOut scan; coopforeign::OwnerScan owners;
        const bool ok=coopown::GdcScan(&bytes[0],bytes.size(),paths[f],&scan);
        const bool ownerOk=coopforeign::ScanCharOwners(&bytes[0],bytes.size(),paths[f],&owners);
        std::vector<dupsquad::Rec> records; size_t stop=0;
        bool parsed=dupsquad::ParseAllAt((const unsigned char*)&bytes[0],bytes.size(),&records,&stop);
        bool prefix = false;
        if(!parsed && paths[f].size()>=10 && paths[f].substr(paths[f].size()-10)=="quick.save" && stop>12 && stop<bytes.size()) {
            // quick.save has additional engine data after its GDC records; parse only that complete prefix explicitly.
            dupsquad::Reader reader((const unsigned char*)&bytes[0],bytes.size());
            reader.I(); reader.I(); const int count=reader.Count(60);
            if(reader.ok) {
                records.clear(); records.resize((size_t)count);
                for(int r=0;r<count && reader.ok;++r) dupsquad::ReadRec(reader,&records[(size_t)r]);
                prefix=reader.ok; if(prefix) stop=reader.p;
            }
        }
        std::set<std::string> refs, squads, characterRecords;
        for(size_t r=0;r<records.size() && (parsed || prefix);++r) {
            if(records[r].type==30) squads.insert(records[r].sid);
            if(records[r].type==36) characterRecords.insert(records[r].sid);
            std::vector<std::string> vals=records[r].named; vals.insert(vals.end(),records[r].inst.begin(),records[r].inst.end());
            for(size_t v=0;v<vals.size();++v) {
                std::string target=vals[v];
                const size_t slash=target.find_last_of("/\\");
                if(slash!=std::string::npos) target=target.substr(slash+1);
                if(target.size()>8 && target.substr(target.size()-8)==".platoon") target.resize(target.size()-8);
                if(ids.count(target)) refs.insert(target);
            }
        }
        std::cout<<"{\"path\":"; quoted(paths[f]);
        std::cout<<",\"bytes\":"<<bytes.size()<<",\"scanOk\":"<<(ok?"true":"false")<<",\"ownerScanOk\":"<<(ownerOk?"true":"false")<<",\"recordsOk\":"<<(parsed?"true":"false")<<",\"parsedBytes\":"<<stop<<",\"recordPrefixOk\":"<<(prefix?"true":"false");
        std::cout<<",\"characters\":"; strings(scan.chars); std::cout<<",\"characterRecords\":"; strings(characterRecords);
        std::cout<<",\"charactersFull\":"; strings(scan.charsFull);
        std::cout<<",\"items\":"; strings(scan.items);
        std::cout<<",\"owners\":"; strings(owners.owners); std::cout<<",\"squadRecords\":"; strings(squads);
        std::cout<<",\"squadReferences\":"; strings(refs); std::cout<<"}\n";
        if(!ok || !ownerOk || (!parsed && !prefix)) return 5;
    }
    return 0;
}
