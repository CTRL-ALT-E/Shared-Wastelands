    if(mode!="unused") {
        const bool control=(mode=="records-off" || mode=="no-profile" || mode=="test-store");
        if(mode=="records-off") fixtureRecords=0;
        if(mode=="no-profile") fixtureRedirect=false;
        if(mode=="test-store") {g_ownStoreAuto=0;g_ownStoreName="manual-test-store";}
        if(mode=="known-store-race" || mode=="newgame-held") CHECK(OwnStoreLookupLoadRefused()==0);
        if(mode=="prior-completion") {g_tkDoneValid=true; g_tkDoneGen=7; g_tkDoneStore=old; g_tk.phase=kTkDone; g_tk.store=old; g_tk.linkGen=7;}
        HANDLE lock=INVALID_HANDLE_VALUE;
        if(mode=="bad-read") injectBadRead=true;
        else if(mode=="enum-error") injectEnumError=true;
        else if(mode=="mixed-unreadable") {
            const std::string unknown=fixtureTop+"\\mp-unknown";
            CHECK(MakeDirs(unknown));
            const std::string f=unknown+"\\own.index";
            CHECK(WriteAllFlushed(f,"unknown",7));
            lock=U8CreateFile(f.c_str(),GENERIC_READ,0,0,OPEN_EXISTING,0,0);
            CHECK(lock!=INVALID_HANDLE_VALUE);
        } else {
            lock=U8CreateFile(index.c_str(),GENERIC_READ,0,0,OPEN_EXISTING,0,0);
            CHECK(lock!=INVALID_HANDLE_VALUE);
        }
        CHECK(OwnTakeHold(7)==0 && takeStarts==0);
        if(lock!=INVALID_HANDLE_VALUE) CloseHandle(lock);
        injectBadRead=false; injectEnumError=false;
        if(control) {
            CHECK(OwnStoreLookupLoadRefused()==0);
            OwnTakeLoadGone(); puts("PASS disabled/no-profile/manual-test control"); return 0;
        }
        CHECK(OwnAutoStoreWant()==old); // successful lookup does not prove this request performed its take
        CHECK(cooppre::PreWaitDecide(cooppre::kPhDone,1,1,1,0,0)==cooppre::kPreGo);
        CHECK(takeStarts==0); // a completed world preload bypasses the initial take branch
        if(mode=="newgame-held") CHECK(cooppre::PreNewGameGateAsk(cooppre::kPreNgGoAfterHold)==1);
        CHECK(OwnStoreLookupLoadRefused()==1);
        CHECK(!g_tkDoneValid); // no successful take manufactured
        if(mode.compare(0,14,"request-clear-")==0) {
            g_pre.phase=mode=="request-clear-inflight"?cooppre::kPhFetch:cooppre::kPhReleased;
            g_preVerdictPending=mode=="request-clear-inflight"?0:cooppre::kPreGo;
            g_preNgGatePassed=1; g_preHolding=true;
            unsigned char request[512]={0};
            *(int*)(request+kSaveRequestCodeOff)=2;
            if(mode=="request-clear-declined") {
                declineClear=true; CHECK(ClearLoadRequestCode(request)==0); declineClear=false;
                CHECK(OwnStoreLookupLoadRefused()==1 && *(int*)(request+kSaveRequestCodeOff)==2);
            }
            if(mode=="request-clear-fault") {
                CHECK(ClearLoadRequestCode((void*)1)==-1);
                CHECK(OwnStoreLookupLoadRefused()==1);
            }
            CHECK(ClearLoadRequestCode(request)==1 && *(int*)(request+kSaveRequestCodeOff)==kSaveRequestNone);
            CHECK(OwnStoreLookupLoadRefused()==0); // no idle frame needed before a fresh retry
            CHECK(g_pre.phase==cooppre::kPhIdle && g_preVerdictPending==0 && !g_preHolding && g_preNgGatePassed==0);
            CHECK(settleDrops==1); // old settle abandoned now, not accidentally used by the next load
        }
        if(mode=="auto-store-drain") {
            CHECK(!coopown::AutoStoreOpenWanted(true,true,false,"","previous-auto",true));
            CHECK(!coopown::AutoStoreCloseWanted(true,"previous-auto","",false,true));
            CHECK(!coopown::AutoStoreCloseWanted(true,"previous-auto","",true,false));
            CHECK(coopown::AutoStoreCloseWanted(true,"previous-auto","",true,true));
            CHECK(!coopown::AutoStoreCloseWanted(false,"manual-test","",true,true));
        }
        if(mode=="failed-clear") {
            // Model a request whose clear failed: no request-gone edge is delivered.
            CHECK(OwnStoreLookupLoadRefused()==1);
            CHECK(OwnAutoStoreWant()==old && OwnStoreLookupLoadRefused()==1);
        }
        if(mode=="target-world") fixtureWorld="other-title";
        if(mode=="target-id") fixtureId="different-world-id";
        if(mode=="target-profile") g_profPickedId="other-profile";
        if(mode=="target-folder") g_profSaveFolder="other-save-folder";
        if(mode.compare(0,7,"target-")==0) { CHECK(OwnStoreLookupLoadRefused()==0); puts("PASS target change discards prior request refusal"); return 0; }
        if(mode=="disable-after-failure") {fixtureRecords=0; CHECK(OwnStoreLookupLoadRefused()==0); fixtureRecords=1; CHECK(OwnStoreLookupLoadRefused()==0);}
        else {
            if(mode=="busy-cancel") g_tk.phase=kTkBusy;
            if(mode=="refused-cancel") {g_tkDoneValid=true; g_tkDoneRefused=true;}
            OwnTakeLoadGone(); // same production callback used by PreloadNoRequest on kSaveRequestNone
            CHECK(OwnStoreLookupLoadRefused()==0);
            if(mode=="busy-cancel") CHECK(g_tk.phase==kTkNone);
            if(mode=="refused-cancel") CHECK(!g_tkDoneValid && !g_tkDoneRefused);
        }
        CHECK(OwnTakeHold(7)==1 && takeStarts==1); // fresh request can begin its real take
        std::vector<char> unchanged;
        CHECK(ReadAll(index,&unchanged) && std::string(unchanged.begin(),unchanged.end())==body);
        CHECK(!DirExistsA(fixtureTop+"\\"+named));
        printf("PASS %s: same request refused, cleanup permits fresh take, original index intact\n",mode.c_str()); return 0;
    }
