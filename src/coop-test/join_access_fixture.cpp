// Compile and run through tools/test_join_access.py.
#include <windows.h>
#include <cassert>
#include <sstream>
#include "steamfriends.h"
#include "accessrule.h"

namespace MyGUI {
    const size_t ITEM_NONE = (size_t)-1;
    struct Gui {};
    struct UString { UString(const char*) {} };
    struct MultiListBox {
        size_t picked;
        MultiListBox() : picked(0) {}
        void removeAllItems() { picked = ITEM_NONE; }
        void addItem(UString) {}
        void setSubItemNameAt(int,size_t,UString) {}
        void setVisible(bool) {}
        size_t getIndexSelected() { return picked; }
        void setIndexSelected(size_t index) { picked = index; }
    };
    struct EditBox { void setCaption(UString) {} void setVisible(bool) {} };
    struct Button { void setEnabled(bool) {} };
}
struct UiNames { int friendList, friendEmpty, friendRefreshBtn; };
static const UiNames& NM() { static UiNames n; return n; }
static MyGUI::MultiListBox list;
static MyGUI::MultiListBox* UiMulti(MyGUI::Gui*, int) { return &list; }
static MyGUI::EditBox* UiEdit(MyGUI::Gui*, int) { return 0; }
static MyGUI::Button* UiBtn(MyGUI::Gui*, int) { return 0; }
static std::vector<steamfriends::FriendRow> g_friendRows;
static int g_panelScreen=2, g_friendShows, g_friendJoinFrom, g_pressBoxReturn;
static long g_friendListShownGen=1, generation=2;
static volatile LONG64 g_pressFailed;
static volatile LONG g_panelWanted;
static unsigned long long g_friendSelId=42, g_friendJoinId=99;
static std::string g_friendSelName="Friend", status;
static bool hosting, refreshed;
static long SteamFriendsGen() { return generation; }
static int SteamFriendsShows(std::vector<steamfriends::FriendRow>* rows) {
    if (!hosting) return steamfriends::kShowNobodyHosting;
    steamfriends::FriendRow row; row.id=42; row.sameVersion=1;
    rows->push_back(row);
    return steamfriends::kShowList;
}
static bool SteamFriendRowNow(unsigned long long id, steamfriends::FriendRow* row) {
    row->sameVersion=1; return hosting && id==42;
}
static void PanelSetStatus(const char* s) { status=s; }
static void SteamFriendsRefresh() { refreshed=true; }
static void DebugLog(const std::string&) {}
static void ErrorLog(const std::string&) {}
static void UiRaiseNoticeTitled(const char*, const char*) {}
static void PanelIntro() {}
namespace coopui {
    static const char* PanelRefusalText(int,const char*) { return ""; }
    static const char* PressBoxTitle(int) { return ""; }
}

static std::string g_dir="fixture", rulesText;
static bool g_accessRead, g_accessUnreadableSaid, accessExists, accessReadable;
static unsigned long long g_accessStamp;
static accessrule::Rules g_accessRules;
static DWORD accessTime=1;
static int reads=0;
static BOOL U8GetFileAttributesEx(const char*, GET_FILEEX_INFO_LEVELS, WIN32_FILE_ATTRIBUTE_DATA* out) {
    if (!accessExists) { SetLastError(ERROR_FILE_NOT_FOUND); return FALSE; }
    out->ftLastWriteTime.dwHighDateTime=0;
    out->ftLastWriteTime.dwLowDateTime=accessTime;
    return TRUE;
}
static bool AuthReadText(const std::string&,std::string* out,bool* present) {
    ++reads; *present=accessExists; *out=rulesText; return accessReadable;
}
static std::string N(long long n) { std::ostringstream s; s<<n; return s.str(); }
static void Log(const std::string&) {}
static void AccessUnreadableSay(const std::string&) { g_accessUnreadableSaid=true; }

#include "join_access_under_test.inc"

int main() {
    // The friend row vanishes just before a normal button press.
    MyGUI::Gui gui;
    PanelPushFriends(&gui);
    assert(list.picked == MyGUI::ITEM_NONE && g_friendSelId == 42);
    assert(PanelFriendPress() == 0 && refreshed && g_friendJoinId == 0 && !status.empty());
    hosting=true; ++generation;
    PanelPushFriends(&gui);
    assert(list.picked == 0 && PanelFriendPress() == 1 && g_friendJoinId == 42);
    // The existing address edit/paste path clears the Steam selection explicitly.
    PanelDropFriendPick(&gui);
    assert(PanelFriendPress() == 1 && g_friendJoinId == 0);

    // First read failure refuses admission, while a readable allow list is applied.
    accessExists=true;
    assert(!AccessRefresh() && !g_accessRead && g_accessUnreadableSaid);
    accessReadable=true; rulesText="mode allowlist\nallow 42\n";
    assert(AccessRefresh() && g_accessRead && g_accessRules.mode == accessrule::kModeAllowlist);
    assert(accessrule::Decide(g_accessRules,true,42,false,0) == accessrule::kAdmit);
    assert(accessrule::Decide(g_accessRules,false,0,false,0) == accessrule::kNotAllowed);
    // Cache hits and transient failures preserve the last rules. Changes and removal reload them.
    assert(AccessRefresh() && reads == 2);
    ++accessTime; accessReadable=false;
    assert(AccessRefresh() && g_accessRules.mode == accessrule::kModeAllowlist);
    accessReadable=true; rulesText="mode open\nblock 42\n";
    assert(AccessRefresh() && accessrule::Decide(g_accessRules,true,42,false,0) == accessrule::kBlocked);
    accessExists=false;
    assert(AccessRefresh() && accessrule::Decide(g_accessRules,false,0,false,0) == accessrule::kAdmit);
    puts("PASS: stale Steam selection, explicit address choice, and access read/cache/reload/failure");
}
