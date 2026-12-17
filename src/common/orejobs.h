#pragma once
#include "poskey.h"
#include <map>
#include <sstream>
#include <string>

namespace orejobs
{
// A hint is local to a guest profile and world. A job must still name the
// original five handle words. Never use job position or nearest ore.
typedef std::map<std::string,std::string> Hints;
const size_t kMaxHints = 512;
inline std::string Id(const unsigned int* h)
{
    if (!h || h[0] || !h[1] || !h[2] || !h[3] || !h[4]) return "";
    char id[64];
    std::sprintf(id,"%u/%u/%u/%u",h[1],h[2],h[3],h[4]);
    return id;
}
inline bool Ore(const std::string& key)
{
    char sid[64]; int x,z; long a,b,c;
    if (key.size() >= 64 || key.find_first_of(" \t\r\n") != std::string::npos ||
        !poskey::ParseKeySpotH(key.c_str(),sid,sizeof(sid),&x,&z,&a,&b,&c)) return false;
    return !std::strcmp(sid,"42248-gamedata.base") || !std::strcmp(sid,"42249-gamedata.base");
}
inline bool Remember(Hints& m,const std::string& id,const std::string& key)
{
    if (id.empty() || !Ore(key)) return false;
    Hints::iterator it=m.find(id);
    if (it==m.end())
    {
        if (m.size()>=kMaxHints) return false;
        m[id]=key;
        return true;
    }
    if (it->second==key || it->second=="-") return false;
    it->second="-"; // conflicting handle observations cannot select a deposit
    return true;
}
inline std::string Encode(const Hints& m,const std::string& world)
{
    std::string text="ore1 "+world+"\n";
    for (Hints::const_iterator i=m.begin();i!=m.end();++i)
        text+=i->first+" "+i->second+"\n";
    return text;
}
inline bool Decode(const std::string& text,const std::string& world,Hints& out)
{
    if (world.empty() || text.empty() || text.size()>65536 || text[text.size()-1]!='\n') return false;
    std::istringstream in(text);
    std::string line;
    if (!std::getline(in,line) || line!="ore1 "+world) return false;
    Hints tmp;
    while (std::getline(in,line))
    {
        size_t space=line.find(' ');
        if (space==std::string::npos || space==0 || space>43 || tmp.size()>=kMaxHints) return false;
        std::string id=line.substr(0,space), key=line.substr(space+1);
        if (id.find_first_not_of("0123456789/")!=std::string::npos || tmp.count(id) ||
            (key!="-" && !Ore(key))) return false;
        tmp[id]=key;
    }
    out.swap(tmp);
    return true;
}
inline std::string Missing(const Hints& m,bool guest,int task,const unsigned int* h,bool resolved)
{
    if (!guest || resolved || task!=87) return "";
    Hints::const_iterator it=m.find(Id(h));
    return it==m.end() || it->second=="-" ? "" : it->second;
}
inline bool Exact(const std::string& wanted,const std::string& got,bool unique)
{
    return unique && wanted==got && Ore(wanted);
}
}
