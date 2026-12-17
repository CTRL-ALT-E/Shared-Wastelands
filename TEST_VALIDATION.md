# Windows test validation

## I05 writer changes and overlapping withdrawals - December 16, 2026

**Local validation only.** No new persistent loss or duplication reproduced. No runtime changes, rebuild or full-suite rerun. Both isolated copies matched the c3ce6f62 manifest below. Restored all 1,630 files from the preserved interruption into fresh working folders. One server bound only to 127.0.0.1, two game launches, both showed Steam DLL error. Both leave saves completed and the server drained. Evidence in ignored build/i05-lab, Host-4.log, Client-4.log, commands4.log and server-4.log.

- v100 x64 from repository root, run `cl /nologo /MD /EHsc tools\test_writer_return.cpp /Fobuild\ /Febuild\test_writer_return.exe && build\test_writer_return.exe`. Four cases passed. The fixture uses production RETURN decoding, writer selection, placement decisions, full box record serialization and final ANSWER decoding. It models a lost reply after persistence or an interruption before persistence, with or without a new ledger line. Across writers 2, 3 and 0 the stored quantity ended at two from one plus one owed. A different asker or holder did not match. The earlier test_interrupted_box.cpp also passed all four controls.
- Real engine, same owner. Transfer 967220476 settled at 66.661 s without rebuilding. Both games showed two plates in the chest and the guest had two. With itemtest confirmdelay 30, guest itemtake at backpack_content 3,0 overlapped host itemtest takeone 1 own on bread (request 1008145395). Both eventually agreed on one bread and two plates in storage. A late YES after rollback temporarily placed an extra plate at guest time 175.759 s. Recovery removed it at 186.714 s. Moving that copy during the interval was not tested.
- Added four disposable plates during request 1008145396, bringing the total to eight. For 1008145397 the guest split five to four at host time 272.318 s and the host took four to three at 279.966 s before the guest rollback at 296.792 s. After settlement, chest/host/guest counts were 5/1/2. With delay reset to zero the next paired commands ran sequentially (guest 334.862 s, host 336.270 s). Both inventory windows and chest readings showed 3/2/3, no open handovers. The engine handlers performed the moves. A separate guest right-click did not register a transfer, so mouse-only use remains unverified.
- Next checkpoint: exercise the provisional copy before reconciliation and account for it after settlement. Live writer handoff with a lost RETURN answer still needs a controlled writer switch and selective answer interruption. This player-owned chest stayed with slot 0 and confirmdelay affects ITEM_CONFIRM only. The fixture models writers and dropped replies, not live peers or an actual process crash. Real two-account Steam still pending.

## I05 interrupted split recovery retest - December 16, 2026

**Passed for the preserved same-owner restart.** Local source c3ce6f62, Windows ZIP i05-split-recovery-c3ce6f62.zip, SHA-256 `440e78fa25b295da08452549e060e17d0a63fa0f54afc1cdaa9ee4b6b2a1289c`. Both installations matched package ID `111d14bcd4eb1393a5cc80020898160630edd43d1806d89ec28db3030238a520`.

- Replayed the stopped snapshot from the failure below. All 1,630 copied files matched the preserved originals by hash. One fresh server on 127.0.0.1 and two isolated Kenshi 1.0.68 processes, direct mode. Both showed the Steam DLL startup error. No firewall change.
- Host at 52.208 s applied generation 11, adding one iron plate to the original stack. Transfer 1/967220476/0 received a return receipt for that increase. The guest reported verdict 0. At 68.118 s the host closed it without rebuilding. Both handover lists were empty. Both boxinfo readings showed two plates, and the guest loot window showed two in the chest and two in inventory.
- Retried via the guest's in-engine itemtake handler for one at backpack_content 3,0. Both games reported one plate in storage. The guest window showed three separate plates in inventory. Both handover lists were empty again. Both leave saves completed and the server drained. Local logs in ignored build/i05-lab under Host-3, Client-3, server-3 and commands.
- v100 standalone tools/test_interrupted_box.cpp reproduced 4 becoming 5 before the change. All four totals passed afterward, including rebuilding a missing unit when a stored debit left two from three. Also checked wrong writer, stale mark, wrong box, competing claims, wrong cell, quality and excess quantity. Native suite reported 2,423 tests, zero failed, two skipped (external squad evidence and optional report unpacker unavailable). Table, address scan and layout checks passed. Signature proof reused its unchanged pass. Plugin, loader, server and installer builds passed. tools/test_join_server.py passed refusal, retry, saved rejoin and permitted order difference with the staged server.
- Scope is one held split, same owner and writer, readable marked save, plain initial apply and matching stack increase. No format changes. The stored-debit control is a fixture. A writer change during recovery, multiple simultaneous splits, another crash before settlement and two genuine Steam players remain unverified. Next exercise a writer change with an interrupted RETURN acknowledgment.

## I05 split chest transfer in Kenshi - December 16, 2026

**Full restart failed.** ZIP 3360057a (hash and package ID below) was extracted and verified on both isolated Kenshi 1.0.68 copies. The two games used the same throwaway Hub world, separate profiles, loopback only and relaybridge=off. One initial pair, one guest-only relaunch, one full restart, five game processes total. Each showed Steam dll error once. No firewall prompt observed. All five completed menu exits and both server stops drained. No rebuilt runtime or deployment to the installed game.

Host seeded exactly four iron plates (42159-gamedata.base) in a General Storage Chest. Opened the loot UI and used the split-take handler for one plate at backpack_content 3,0. Compared both boxinfo readings and the guest inventory window.

| Scenario | Chest | Guest | Result |
| --- | ---: | ---: | --- |
| Refuse next ITEM_CONFIRM on guest | 4 | 0 | Returned to original stack, both handover lists clear |
| Retry | 3 | 1 | Passed |
| Host delays confirmation 30 s, guest exits before receipt and rejoins | 3 | 1 | Passed. Host held one unit while away, then returned it once |
| Retry after rejoin | 2 | 2 | Passed |
| Delay again, quit both before confirmation, drain server and reload both | 3 | 2 | **Failed. Five plates, both handover lists clear** |

**Evidence.** At host log time 339.603 the box went from two plates to one, and the host recorded a held transfer. At 340.715 and 340.739 the save journal warned that the change was not stored and could not be attributed to a local character. Exit completed at 341.620. Preserved the stopped world, profile data and saves before reload. At 49.220 on restart, generation 11 restored a plate to the stack. At 60.984 the receiver's not-placed verdict led to HovRebuild adding a second replacement at 7,0. The guest applied generation 13. Both sides still showed three in storage after settlement, and the guest visibly held two individual plates. Local evidence under ignored build/i05-lab (pending snapshot, Host-1, Host-2, Client-2before, Client-1, Client-2 and server logs).

**Scope.** The host remained the chest writer. This exercised local rollback and held-line reconstruction, not an ownership change and a lost RETURN answer with 64 existing receipts. The available confirmation delay/refusal commands target ITEM_CONFIRM. They do not fill the return ledger or suppress just the RETURN acknowledgment. The earlier full-ledger fix therefore remains verified by native fixtures only.

**Original reproduction before c3ce6f62.** Compile and run tools/test_interrupted_box.cpp at 1bddde1 as described in its header. On 3360057 three controls pass and the interrupted split fails (4 becomes 5, exit 1). In items.cpp HovLiveCopy uses HovItemIs with exact quantity. A one-unit request does not match a restored two-unit stack. With no exact match elsewhere or return receipt, handrec.h HolderAction permits reconstruction. Do not just accept a larger stack. The same two-unit stack could be the remainder after a stored debit from three. Distinguish these cases using durable evidence of the debit, then rerun both controls and the pending-world restart. Preserve the original snapshot.

## I05 interrupted chest return - December 16, 2026

**Confirmed decision error, corrected in 3360057.** The in-game outpost pass below predates this fix. This earlier regression covers a different return path from the full restart failure above. The regression uses production return encoding, decoding, holder decision, ledger writing, serialization and reload. It counts requests to place an item, without creating an engine item.

1. Populate holder 0's 64 receipt slots with older requests from player 2. Send a new return from player 1. Its ID sorts lower because the player number occupies higher bits than the request counter. Previously the capacity limit discarded this new ID in the same write, even though the item was accepted.
2. Drop the success response, reload the written ledger and replay the same message twice. The original code requested another placement. A second failing fixture included an adjacent return and a clock-based change in the same write. Both failed with the lost-DONE assertion.
3. The corrected code favors the current batch over earlier returns when choosing what to discard. The normal clock cutoff, sorted bytes, slot sizes, save format and protocol are unchanged. The integrated batch case in t1533d_review_folds now requests one placement and answers both repeats as already present. A separate local matrix passed 768 write/reload combinations (known base or new line, three requester slots, ascending or descending order, 1 to 64 returns).

**Limits and next checkpoint.** The history remains bounded. A later write may retire an older receipt, and a single batch over 64 cannot fit. Exercise an interrupted real chest transfer across a writer change, lose the acknowledgment, reload and count items in the chest, on the ground and in both inventories. Include late replays after subsequent writes. Two-account invite and relay coverage is also outstanding.

**Windows validation.** v100 x64 native suite: 2,423 tests, 0 failures, 2 existing skips (external squad evidence and optional report unpacker unavailable). Both the single-return and batched focused tests passed. All 863 address rows carried signatures. The unchanged-input stamp reused the previous proof. RVA scan: 572 files, zero unexpected matches, zero stale exceptions. Layout, plugin link, 174 MyGUI imports, loader, server and installer gates passed. A fresh extraction of the 17-file mod payload passed check_friend_build.py.

- Local ZIP `build/package/i05-return-local-3360057a.zip`, SHA-256 `9224879a7460101c4c1d86ccb0ec857dd362fc44556ab433f81c61b851826589`.
- Package ID `6ac07d607814f0c27a859468806b5088d19390a9d9dcd726e1050aac7b968a63`. QuickCheck ran the extracted server from the local lab. Both loopback-only starts, refusal cases, corrected retry, guest rejoin, permissive order and clean shutdown passed. Only the QuickCheck server was updated. For future game tests stage and verify this complete package on both copies. The subsequent in-game checks are recorded above.

## Outpost restart and guest rejoin - December 16, 2026

One full restart of both games and the world server from the previous outpost saves, then a separate guest quit and reconnect while the same host and server stayed online. Three isolated game starts in this pass. Same 476add73 game package with the 8e1315ed loopback server. Each game start displayed Steam dll error once and ran direct only. No firewall prompt observed.

- Both games loaded one completed gate (5/5), upgraded wall (2/2) and generator (13/13) at the original keys, owner slot 0, no live old wall. The gate was shut and locked at generation 4. Both generator switches were on.
- The guest completed a leave save in 359 ms. During the absence the host switched off the generator. The returning guest saw it off, all three structures and the same locked gate. Guest unlock produced generation 5 on both sides. Guest relock reached generation 6 on the host. Switching the generator on again reached the guest.
- In-engine command checks, not mouse-driven upgrade controls. Both final leave saves completed (390 and 437 ms). Server drained. The stopped-profile audit matched the same three building keys and nonces. QuickCheck passed strict refusal, corrected retry, saved rejoin, permissive order and both endpoint checks. No code fix indicated.
- Guest-initiated upgrade, connected wall geometry, actual grid output and two-account Steam remain open. The upgrade test command is owner-only. Use the normal guest build UI with research unlocked. See [short Steam pass](STEAM_TEST_CHECKLIST.md).

## Player-built outpost and startup prompts - December 16, 2026

One new local pair after closing both old launcher windows. Both games verified against package 476add73 before substituting only the loopback test server (8e1315ed, see below). Both disposable profiles used relaybridge=off. Verified the server socket at 127.0.0.1:27890. No Windows Security dialog observed. Both copied games displayed Steam Error / Steam dll error once each despite an active Steam client, matching runtime files and no app ID overrides. Both proceeded after OK, reported SteamAPI_Init unsuccessful and loaded via direct networking. The client process check alone cannot predict this error. Cause unresolved. No further startup attempts.

- The earlier Hub save loaded. Both games listed the same three completed pieces and one free bed. The host opened the chest with two loaves still visible. The earlier parent-field difference did not prevent this load.
- Kenshi 1.0.68, two game processes, one server. In-game command handlers exercised the placement cursor and commit for a makeshift gate and wind generator. Test materials and progress completed construction. Gate owner slot 0, guest copy slot 1 with owner 0. The host closed the gate. Guest unlock and relock produced matching closed states in both games, lock words 0 and 3 at generations 3 and 4.
- A lone makeshift wall was created by the test placement helper after uneven terrain blocked ordinary placement. The first upgrade had no target. After Defensive Walls research (2915-gamedata.base), the host upgraded 3005 to 3004. Both rosters retired the old key and showed the new wall live at 2/2. This does not prove normal wall placement, joined wall geometry or a guest-initiated upgrade.
- Both games linked the generator to outpost 1 and recorded owner slot 0. The guest applied both host switch changes (1 to 0 to 1). No battery or loaded-grid claim.
- Manual quicksave was refused as designed. Both leave saves completed via the menu (328 and 406 ms). Server drained. The stopped-profile audit matched all three new keys, including placement nonces and owner slots. No runtime permission change.
- Next check after resolving startup: reload both saved profiles and compare gate 3007 at (-39200,-5500), wall 3004 at (-39192.7,-5346.8) and generator 1999 at (-39200,-5200). Verify gate lock, ownership, wall count and generator switch after a full restart and a guest reconnect. Neither was exercised for this new outpost. No Steam invite or two-account check.

## Fast local checks - December 16, 2026

Measured the same staged x64 server (8e1315ed) and two fresh policy scenarios with a stopwatch around Python, including process startup. One run per configuration on the same PC, not a benchmark average.

| Check | Before | First updated run | Repeat |
| --- | ---: | ---: | ---: |
| Strict refusals, corrected retry, saved guest rejoin, permissive order, two endpoint and shutdown checks | 2.947 s | 1.760 s | 0.422 s |
| Probe preparation within updated run | unmeasured | 1.323 s | 0.026 s |
| New server processes per run | 2 | 2 | 2 |
| New Kenshi processes per run | 0 | 0 | 0 |

The installed QuickCheck.cmd also passed in 0.663 s including PowerShell startup. Both server PIDs had only one UDP socket on 127.0.0.1. The quick path asks Windows for both UDP tables directly. The cached probe is checked against its binary digest, compile arguments, source, headers, ENet and toolchain inputs. Fresh worlds and profile records are verified on every run. The staged server must match the compiled server. This does not verify that the server was rebuilt after source edits.

Historical Hub pair logs (seconds from plugin logging start, excluding launcher dialogs) show host/client plugin ready at 16.661/19.896, then 13.328/13.679 after full restart. Squad reads occurred at 64.609/63.321 and 57.598/35.148 respectively, including manual load timing. That run used two games plus one server for each start. No new game timing or restart speedup is claimed. The launcher now waits for the host window, then both fresh plugin signals with timeouts. Tests cover stale logs, Steam Error, process identity, cache invalidation and extra sockets. No new Kenshi launches during optimization. Both existing outpost processes predate the Steam client and lack a fresh plugin log. Do not reuse their failed Steam initialization as a fresh launch test.

## Local launch prompts - December 16, 2026

**Server verified, game startup pending.** The outpost run had disabled router mapping but still listened on all interfaces. Its executable path changed between labs. Windows Security named the world server and asked for public and private network access. The event does not prove which firewall rule triggered it. No permissions or system settings were changed.

- Rebuilt the x64 server with the v100 build script, including the native gate (2,423 tests, 0 failed, 2 skipped). SHA-256 `8e1315edc78771cc8fc10797baf4b417ad671a798bca23295faf30f7e296233d`. Test mode sets the ENet bind address to IPv4 loopback and disables router mapping. Production defaults are unchanged.
- Launcher regressions passed (11 PowerShell workflow tests and 6 process isolation tests).
- The actual Start shortcut stopped before launching with an older server. After staging the rebuild, Preflight detected the already-open test games. No second pair was launched.
- Ran `python tools/test_join_server.py --staged-server <lab-server>` using the same byte-verified executable twice with fresh worlds. Windows reported exactly one UDP endpoint per server on 127.0.0.1 (49494 and 49503). Both logs confirmed no router request and empty queues on shutdown. No Windows Security prompt observed after the runs. Strict refusal, corrected retry, guest rejoin and permissive order handling passed.
- The previous game log reported SteamAPI_Init unsuccessful and Steam unavailable. The outpost run started two copied games directly with zero Steam ID overrides while the client was absent at inspection. Both loaded steam_api64.dll. Installed and staged hashes matched for that library, CSteamworks.dll and kenshi_x64.exe. There is no startup return code identifying the exact modal cause. The client started later. Do not infer that a running client allows two simultaneous copies.
- Next checkpoint: confirm supported isolated game launch and Steam initialization without a modal, then resume the sequence 67 check below with the loopback server. No new game, Steam session or outpost pass in this check.

## Outpost preparation and paired save check - December 16, 2026

**Blocked before world entry** on the same 476add73 package as the house test. Both staged copies passed the package comparison. Windows Security covered both offline game startup prompts. No network permission granted by the tester. Zero admissions, server stopped normally with an empty write queue. No outpost reconnect or restart was completed.

**Passed offline** on Windows with the existing native executable (2,423 tests, zero failures, two skips) and `python tools/test_piece_owners.py` (removed owner, foreign veto, read retry, cache reuse and slot change). No runtime rebuild or gameplay change.

**Paired records** from the completed Hub run below, checked using the production record decoders. With the x64 v100 environment loaded, compile from the repository root with `cl /nologo /EHsc /MD tools\audit_base_pair.cpp src\common\storemeta.cpp /Fobuild\ /Febuild\audit_base_pair.exe`. Run `build\audit_base_pair.exe OWNER_DIR PEER_DIR OWNER_SLOT FULL_KEY [FULL_KEY ...]` on stopped disposable player directories containing own.index and pp.build.rec. Use full keys from the build roster. Exit 0 means the requested completed owner rows and recorded peer copies agree on identity and attachment fields. Exit 1 means at least one missing or inconsistent pair. Exit 2 means invalid input or unverifiable records. This does not check access rights, transforms or live rendering.

- Eight controls behaved as expected. The house passed. Wrong slot, reversed profiles and missing key returned 1. Same profile, different world, flipped byte and truncated file returned 2.
- Compared the same final guest snapshot against two owner snapshots. For the earlier one, used an isolated copy of the previous record with a reconstructed index entry from the first session log (sequence 57, 776 bytes, CRC c281c5ac). All three keys matched. At sequence 67 (688 bytes, CRC b2de8999) the house still matched. Chest and bed retained the same placement nonces, but the owner now had empty parent keys and world coordinates. Both guest copies still named the house. The owner roster reported both via scan without a parent. No loss of access was observed during the prior run. Whether this affects a subsequent restore remains open. Preserve the original snapshots.
- Resume with the staged pair after the OS prompt is resolved. Check the chest and bed on entry from sequence 67 before building outside town. Record a player-built house, gate and wall by key, exercise guest lock and unlock, compare after guest reconnect and after both games and the server restart. Then test upgrades and power. Steam accounts remain untested.

## Shared base - December 16, 2026

**Passed locally** on the Windows package from 476add73 (SHA-256 f0b01755eebaf96ad146a4f611c2500f44a17fc1c8418aa1144a23be1e7b2cc0). Two isolated Kenshi 1.0.68 processes, separate identities and saves, direct local networking. Two paired starts, one full restart of both games and server, four graceful game exits. Both server stops drained all writes. No runtime change.

1. Set Base access to Owner only. Buy a ruined Storm House in the Hub as slot 0, repair it, build a General Storage Chest and Bed inside and add four loaves. Use disposable data and engine test commands for setup. Before team formation, slot 1 saw the door refusal and the chest open was denied. Invite and accept, save both sides and stop the server.
2. Restart without a new invitation. Confirm founder slot 0 and member slot 1, one restored house with its original furniture and four loaves. Use the engine door orders on the closed door as each character. Both produced named open events. The guest toggled lock intent while open. Closing at the host yielded a closed, locked door on both sides (generation 11). Guest unlock yielded closed and unlocked on both (generation 12).
3. Open the same inventory on each side in turn through the engine loot window and transfer one unit via the split path. Both logs showed 4, 3, 2. A split request without a visible inventory was correctly refused and left four. This checks the chest count, not every possible inventory transaction.
4. With the characters on the ground floor, right-click the same bed as guest, get up, then repeat as host. Verify Sleeping and sleepinbed on the active player, the matching remote pose with the same bed and house keys, occupancy 1/1 during each turn and 0/1 after the host stood up. A scripted task number alone did not establish sleep. The pass is based on actual right-clicks, visible state and both logs.

Only the bed was tested via normal mouse interaction. Door and storage actions used the game's handlers through test commands. No simultaneous contention, ex-member, player-built outpost, upgrade, Steam or Internet claim. Repeat with two accounts using the [Steam checklist](STEAM_TEST_CHECKLIST.md).

## Guest admission and reconnect - December 16, 2026

Local Windows test package built from 476add73baaaa44d0fba9bfc02397ba03fa3a23a. Runtime sources unchanged from 053493b. Later changes only refine the test and documentation. No new release.

- Full VC++ 2010 x64 build with SDK 7.1 and Boost 1.60. Client, loader, standalone server and Setup linked. Native suite reported 2,423 tests, zero failed, two skipped (external squad samples and optional report unpacker unavailable). Both signature tables reproduced 863/863 rows. RVA scan 572 files, zero hits, eight allowed, zero stale. Layout, dependency, export, all 174 MyGUI imports and ZIP checks passed. Installed files matched the manifest before both starts. Setup UI was not used.
- Focused checks passed for join/access, folded menu actions, failed-load cleanup, title refusal, 25 profile take scenarios, seven renamed-store scenarios and four package comparison tests.
- Final ENet regression ran four strict disposable worlds against the rebuilt server. Each refused store protocol 186 vs 187, live protocol 253 vs 254, reversed order, changed mod and missing mod. Each then accepted the corrected guest, restored the saved marker and same slot after disconnect and retained two profiles and slots on disk. A separate permissive world admitted reversed order with the world's comparison list. The test clients report a save through the profile protocol, not a character file. Early probe failures exposed immediate disconnect dropping the pending save marker and simultaneous close during server refusal. The probe now drains on normal exit and receives server-initiated closes. Production code already uses deferred disconnect.
- Kenshi 1.0.68 direct-address test, one guest game at a time, one continuously running local server. Guarded widget events exercised the actual Join and Play handlers. A strict synthetic list produced the visible MODS DON'T MATCH box naming TrialSand.mod, with profiles.txt byte-identical. OK returned to Join. A mouse attempt collapsed the address fold after using the widget driver. Reopening the fold and using the Join handler worked. The test corrected only the disposable server list, without changing active mods. Same-process retry reached the existing profile. Back disconnected from the lobby and Join returned to it. Play loaded the saved guest.
- Two game starts, two completed menu save/exits, one full guest restart and rejoin. Both loads used the same keyed save folder and slot 1, with one own character, zero roster conflicts and 1,000 cats. Save mark advanced from 24 to 26. Money, research, map and faction restoration flags were set. Both exits acknowledged the reliable queue and the server stopped with no pending writes. The first quit command status poll timed out but the actual exit, save and subsequent reload were verified independently. Exactly two existing profiles remained.
- No runtime defect established by these scenarios. No two live Kenshi players, Steam discovery, invite, relay, forced network loss, mouse-only flow, inventory conservation or shared-base test. See [the Steam checklist](STEAM_TEST_CHECKLIST.md).

This candidate contains the profile-recovery, failed-load cleanup, ownership-read retry and native Host/Join menu changes described in PLAYER_PATCH_NOTES.md. No save-format or networking-architecture rewrite is included.

## Actual engine evidence

The final Windows plugin was installed only into an isolated game copy with disposable profile data. In one running Kenshi 1.0.68 process, the ordinary Host world action encountered an exclusively locked old-name profile index after a world rename. The actionable refusal remained visibly on screen after connection cleanup. No new empty profile store appeared. After unlocking the file and acknowledging the notice, the same Host action recovered the same profile without restarting: one character, 1,000 cats and the recorded research, map and faction data. The disposable save completed and the game/server exited normally.

Host collapsed/Manage world expanded were inspected at 1128 x 634 render size (1130 x 665 including window chrome). Host, Manage world, Advanced, Join and direct-address controls were inspected in a separate UI-only launch at the launcher's minimum supported 1024 x 768 mode. Helper text did not overlap the management buttons. A requested 640 x 480 mode was rejected by the launcher before engine launch; it is not claimed as tested or supported here. Extreme overflow geometry is fixture-tested; below-minimum render modes and scrollbar interaction are not engine-verified.

Automation invoked existing guarded widget events and the real Host/load/save/quit handlers. These are real in-engine UI and persistence observations, not a mouse-only end-to-end Start.cmd acceptance test. No new Steam invite/relay or two-player session ran on this candidate.

## Native and build checks

- Visual C++ 2010 x64, Windows SDK 7.1 and Boost 1.60 retained.
- Native suite: 2,423 tests, zero failures, two existing optional-evidence skips (t802_real_squad_files, t1402_report_unpacker). The unchanged suite inputs were compiled with v100; the executable was run again against final source after the UI changes.
- Production-path regressions: renamed-store selection, 25 take/refusal/request-cleanup scenarios, locked/partial index reads, interrupted own-record replay, failed-load lease release, ownership/cache recovery and join/access guards pass.
- New regressions reproduce both missing notice publication and the stale-welcome cleanup failure on pre-fix revisions. Final publication, repeated refusal, acknowledgment, successful-welcome cleanup and busy/other-notice controls pass.
- Compact packing: 247,500 cases, including 40,535 minimum-row overflow cases; the control viewport ends before the measured helper/status band and the native list retains a header plus a readable row. Folded-address/host/reset/busy enable guards pass.
- Client, loader, server and installer built/linked. Layout checks, 572-file RVA scan (zero hits, eight allowed, no stale entries), all 174 MyGUI imports, loader and client export/dependency gates pass. Signature proof reused its valid unchanged-input stamp; it was not represented as a fresh executable-wide proof.
- Final UI-only rebuild reused verified unchanged object inputs and retained all link/import checks; server and installer source inputs are unchanged from their passed build. Package freshness, payload hashes, manifest and ZIP checks pass on the tested candidate and are repeated for the public release artifact.

## Limits

Real Steam friend discovery/invites/relay, two active players on this exact package, broad mod compatibility, reset/import gameplay and shared door/storage/bed permissions remain unverified. A local load/retry success does not close all reconnect, save-growth or gameplay reports. No real saves, retail/Workshop installation, active mod order or system audio/display settings were changed. Private raw evidence is retained locally and is not part of this branch or package.


## Portable release artifacts

The v100 MyGUI/Boost headers embed eight absolute diagnostic filenames (four narrow and four UTF-16 labels). A strict build step converts only those known standalone .rdata labels in both encodings to repository-relative filenames without changing any executable bytes, addresses, section layout, assertions or exception checks. Eight regression cases cover exact fixed-size edits, idempotence, refusal of unexpected/executable strings, signed images and invalid images. Import/export checks pass after normalization. The normalized payload itself repeated the real visible-refusal/same-session-recovery and both resolution checks described above.

Manifests retain the exact source commit and relative payload sources, without the machine-local checkout folder. All ten package fixture tests pass, including stale binary, missing file and corrupted-copy refusals. No private raw evidence or proprietary game/SDK files are included in the release package.

## December 17, 2026 - local persistence candidate based on 77710a7f

- S05 remains open. The 41 standing-job observations in the previous disposable outpost, base and chest logs had zero standing jobs. They cannot establish how a guest restores natural ore targets or machine jobs. Next capture a guest with ordered iron, copper and refinery jobs before saving and after two reloads, with a host control.
- I05 (1ecce8e). On the baseline, four of eight paired counts were 4 instead of 3. With the change, all 12 single and paired counts in test_interrupted_box passed. Both, either or neither stack already restored, same-cell and repeated-ID conflicts, stale marks, writer mismatch and unrelated quantity changes were checked. test_late_box and test_writer_return each passed four cases. These tests use native recovery decisions with synthetic inventory and verdicts. They do not exercise the engine swap or real network timing.
- S04. A second keep-buildings reset can reassign a not-yet-loaded bought house and chest to an outpost because kept-pieces lacks area town handles. Limit proximity and automatic outpost creation to fresh area rows after a successful prior outpost list read. Explicit links still use all rows. Unreadable or missing prior lists retain the previous behavior. No file format change.
- Build tools/test_kept_city.cpp with v100 x64 into build/test_kept_city.exe and run it, then run python tools/test_kept_city.py. Four native cases passed, including the carried gate and a fresh wall. The Dec 17 server from 77710a7f wrote both city keys into a new outpost. The rebuilt server passed two successive --reset-world --keep-buildings operations in a temporary directory. Each kept the piece file identical, with the same owner and furniture link, no city keys on an outpost and one additional original world folder. The fixture starts with unfinished rows from an earlier reset. No first-reset loss or in-game city purchase was reproduced.
- Windows x64 v100 plugin, loader, server and installer built. Both executable signature tables matched all 863 entries. Final native suite reported 2423 tests, 0 failed, 2 skipped (external squad evidence and optional report unpacker absent). No Kenshi or Steam session was run for this candidate.

## Local follow-up to df1f8181 - repeated reset read failures

On a disposable copy of the unfinished city fixture the 17.2 server accepted an invalid or empty kept-pieces.txt and produced an active world without the house. Invalid or empty kept-state.txt was treated as all rows pending. Locked files failed later during the reset. These cases differ from a valid list with a lost town association.

KeepResetWorld now decodes the listed files under lock before staging and reuses the decoded rows. A genuinely absent progress file keeps its prior behavior. No on-disk format change. The existing game UI has a generic reset failure, with details in the server log.

Windows v100 server build passed, 2423 native tests reported, 0 failed, 2 skipped. Run python tools/test_reset_read.py after building the city fixture described above. Both files passed locked, empty and malformed refusal checks followed by successful retry. The three controls passed (no keep, first reset, completed rows). Both test_kept_city.py reset cycles passed. No gameplay, game client rebuild or Steam test for this server-only follow-up. Excluded from the staged 17.2 package.
