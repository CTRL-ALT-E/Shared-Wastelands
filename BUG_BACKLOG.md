# Shared Wastelands bug backlog

Audit date: 2026-12-11. Upstream main is `4a61fbe046e45a9f043da51c5b82e91618626a5a` (0.4.6). The fork baseline is `062a314` ([draft PR #1](https://github.com/CTRL-ALT-E/Shared-Wastelands/pull/1)). Public evidence includes [GitHub issues](https://github.com/Melaus123/Shared-Wastelands/issues), [Steam comments](https://steamcommunity.com/sharedfiles/filedetails/comments/3812821104), and [Steam change notes](https://steamcommunity.com/sharedfiles/filedetails/changelog/3812821104). [GitHub #1](https://github.com/Melaus123/Shared-Wastelands/issues/1) is closed. #5–#10 were open at review. Steam dates identify comments, while versions identify release notes. Neither alone verifies the fork's runtime behavior.

**Status.** “Upstream claims narrow fix” means there is a published fix and a related implementation, with broader or later reports still requiring reproduction. “Partial” means upstream addressed only part of the reported behavior, or a related symptom. Open reports and hypotheses lack a live reproduction. A fork fix can cover a specific code path while its broader issue remains open.

**Triage.** P0 means possible irreversible state loss, sessions that cannot continue, or an authority failure that can compromise saved state. P1 means repeated player impact with recovery or narrower scope. M means a focused subsystem change. L means work across subsystems, formats or authority boundaries. Dependencies refer to other IDs or to the roadmap's shared instrumentation work. Unless specified, source basenames resolve under `src/coop-plugin`, shared headers under `src/common`, and `store_main.cpp` under `src/coop-store`.

**Reproduction setup.** Use two independent Steam accounts and two test game installations/profiles, an isolated server and disposable world copies. Start with the same built package, supported game binaries, and matching vanilla mod lists. Name peers A (host) and B (client). Record commit, executable fingerprint, protocol, rules, area/record IDs and redacted logs from both games and the server. Capture initial state, then change one factor at a time (who writes, transport, restart, mod list or network delay). Repeat with both roles swapped and record a single-player control when vanilla behavior is relevant. Never publish raw saves, credentials, IPs or player IDs. Procedures below are ready to execute when a package is available.

## L01 Creation-lease area publication rejected by ordinary writer gate

**Specific path fixed in `6cd7090`:** native/production regressions pass; the fresh-world engine run used four scoped lease writes with server acknowledgement and zero publication faults. See VALIDATION.md. Broader S03/B02 reports remain open.

- **Status:** Confirmed in the local `484b153` run: a nonempty leased area reports `hasFile=1 readDue=0`, a 0-ms outage refusal/journal entry, then `FRESH ... FAULT ... savedNotPublished`. The inspected upstream baseline has this conflicting path; no fix was present there.
- **Cause/evidence:** `store.cpp::AfHolderStep` accepts a server creation lease via `LeaseWriteGate`, without requiring an area-map holder. Its nested `ZoneSaveApplyImpl -> ZoneWriteIsMine -> writerladder.cpp::ZoneWriterDecide` asks the ordinary writer gate again. Before the holder row arrives, this gate refuses publication and journals the file.
- **Triage:** P0 persistence/initial-area availability; complexity M; depends on creation-lease admission, synchronous main-thread saves and area base checks. Related S03/B02 remain open.
- **Implementation:** Carry an exact-area creation-lease grant across its synchronous save only; restore scope even on exception. The writer helper recognizes that grant. File validation, stale-copy checks, EMPTY-first-copy refusal and server lease/base checks stay in force. Report lease writes separately.
- **Reproduce/accept:** Create an empty disposable world and load two profiles nearby. Every nonempty lease write must publish or report a specific remaining refusal, never an outage solely for a missing holder row. Outside that lease scope or in another area, ordinary writer policy must still apply. Run `tools/test_store_faults.py` and the native writer sweep. Actual engine results and limits are in VALIDATION.md; broader area synchronization is not closed.

## L02 Q12 null-target reload selected before NPC container creation

**Specific path fixed in `6cd7090`:** the pre-fix production block fails the fixture, the fix passes, and saved-world runs completed 28 then 32 NPC engine reads with zero Q12 faults or missed swaps. See VALIDATION.md. This does not close C04 or other NPC consistency reports.

- **Status:** Confirmed decision-path defect. Earlier reconnect logs report Q12 for Wolves/Vagrants, then successful `LOAD-OVERRIDE` of those same NPC records. This is not evidence that the NPCs were lost.
- **Cause/evidence:** `store.cpp::detour_activate` combined a readable platoon and an existing target container into `qOk`. A readable platoon without a target became an unknown already-read flag; `squadwriter.h::WakeLoadRoad` selected immediate reload and reported a fault before the engine created/read the target.
- **Triage:** P1 misleading error and incorrect reload selection; complexity M; depends on existing container-load override and wake completion accounting. C04 missing unique NPCs remains unconfirmed.
- **Implementation:** Separate unreadable memory from a target not yet created. The latter uses the existing engine read/swap path and is not marked applied until that hook succeeds. Context, held-area, gone-record, already-filled-container, missing-file and real read-failure checks remain.
- **Reproduce/accept:** Save two nearby profiles, exit games/server, restart the same session, load host then client. NPCs whose targets do not exist at wake must reach the engine read without a null-target Q12 reload; record successful swaps and preserve failure/missed-swap diagnostics. The production-wiring fixture fails against the pre-fix block. See VALIDATION.md for engine evidence and limits.

## L03 Same-name world generation scan poisons reconnect

**Preventive path verified in `54d221c`:** production regression and full build pass; the empty same-name control adopted 0 despite foreign 4/7 saves. Ten completed paired saves and a final full restart passed; latest host key/book agree at 16 after exit. Already contaminated books are preserved, not automatically lowered. Broader S02/N07 cases stay open; see VALIDATION.md.

- **Status/evidence:** Confirmed during the December 12 save-growth baseline attempt. The host's correct key held generation 4; another same-named world's key held generation 7 and a different world ID. At WELCOME, the scanner adopted 7 and sent WORLD_SAVED into the original world. Its server book advanced from 4 to 7; loading the correct generation-4 save was then refused. Raw keys/server logs and a full copy of the disposable server evidence are preserved locally. Normal game/saves were not used.
- **Cause:** `store.cpp::WorldGenScanKeys` used matching name OR matching ID. The existing `profiles.h::SaveDirIsWorlds` policy already rejects a known different ID despite equal names, but this scanner did not use it. The rollback refusal is correct and must remain.
- **Triage:** P0 / M / S02,N07; takes precedence over movement/AI work. This is a confirmed local defect, not a claim that every reconnect complaint shares this cause.
- **Implementation:** Use the existing profile-folder identity policy for stamp candidates, including matching IDs after a rename and the existing upgraded legacy-key timestamp policy. Preserve the selected profile check and stamped-save requirement. No protocol or save-format changes and no automatic generation rollback.
- **Reproduce/accept:** Give one profile saves in two worlds with the same display name but different IDs and generations 4/7. Joining A must scan/adopt only A's generation and must not advance A using B's stamp. Test renamed same-ID worlds, other profiles, legacy timestamps and missing generation fields. `tools/test_world_gen_scan.py` executes the production scanner: the committed pre-fix block adopts a foreign 99 and fails; the fix passes. Full build/engine prevention validation is recorded separately in VALIDATION.md. An already contaminated book is not repaired by merely installing this preventive fix; do not edit its numbers to force a load.

## Evidence from offline runs

- Both Steam game signatures reproduced all 863 rows per executable with no unresolved rows, differences or cross-check failures. This verifies the tables used for these builds, not mod-list admission or GOG compatibility.
- The v100 offline rerun reported 2,421 tests, zero failures and two skips. It exercised Steam connect/presence/list logic, the area state format, ground reconciliation and item-return ledgers. The skips were a missing real-world squad fixture and an upstream report unpacker absent from the public checkout. The unpacker check is separate from mandatory area tests.
- A new v100 regression fixture under `src/coop-test/audit_area_regression.cpp` passed 20 same-size area replacements and recovered the exact last committed payload after a torn temporary write. This rules out unbounded growth from repeated replacement of that single fixed-size sidecar. It does not exercise engine-generated saves, growth in live record counts, or every interrupted-write case.

To repeat the area fixture, load `tools\vc2010-env.bat` in a Command Prompt with the configured v100/SDK paths. From an empty workspace fixture directory, compile `src/coop-test/audit_area_regression.cpp` and `src/coop-plugin/u8file.cpp` with `cl /EHsc /O2 /MD` and link `shell32.lib`. Run the resulting executable with an unused mirror path, such as `zone.4.5` in that directory. A nonzero exit identifies setup (2), commit/stat (3), growth (4), fault fixture (5), or wrong recovered payload (6).

## S01 Save growth prevents load

**December 12 control evidence:** load-blocking bloat remains unconfirmed. The measured ten-pair interval grew 10,236,178 bytes, mostly repair/checkpoint/previous copies; the server logged a failed recycling-eligibility check and retained backups beyond its nominal cap. Live records also increased during simulation. A same-name world identity defect interrupted the initial attempt (L03); it was fixed and tested separately. No speculative compaction or backup deletion was added. The area-state fixture now covers 100 replacements plus grow/shrink and temporary-generation recovery. See VALIDATION.md for counts, interruption/restart limits and local evidence paths.

- **Evidence and status:** [GitHub #7](https://github.com/Melaus123/Shared-Wastelands/issues/7). Partial.
- **Severity, complexity, dependencies:** P0 / L / diagnostics.
- **Implementation and suspected cause:** `store_main.cpp` start-up record walk and `StartProgressWrite`; `writequeue.h`, `areastate.h::Parse`. The server walks the record tree before admission. More records increase start-up cost, but the report names no file, so engine save inflation, sidecar growth and slow I/O remain separate hypotheses.
- **Reproduce:** Clone an affected world. Inventory count/bytes per extension before and after 10 save/quit cycles; reopen each generation and capture last progress step.
- **Implementation and acceptance:** Record size attribution and last-good-generation recovery first. Add compaction only for proven superseded records. Fixture with live records and tombstones retains identical replay hash; injected write failures reopen the last valid generation.

## S02 Existing profile save not recognized after reconnect

- **Evidence and status:** Steam Dec 6 + 0.4.5 notes. Partial.
- **Severity, complexity, dependencies:** P0 / L / S07,N07.
- **Implementation and suspected cause:** `store.cpp::ProfileSaveFolderAtWelcome`, `ProfileSaveIsOwnWritten`; `store_main.cpp::OnProfiles`; `profiles.h::SaveFolderScanChoose`. Welcome scans only `SaveRootDefault()`, then matches the selected profile and world ID. The cached folder is reused on a re-link. A saved display name can exist in another root or under a prior reset ID and fail this lookup. 0.4.5 addressed duplicate internal squad names, a different failure path.
- **Reproduce:** Create same-named profiles in two worlds. Save on client, quit, reconnect by Steam then direct under same identity; repeat with second local save root.
- **Implementation and acceptance:** Resolve by world/player/profile tuple, show searched roots, and offer explicit validated recovery. Original save opens once and mismatched worlds never attach.

## S03 Infinite loading screens

- **Evidence and status:** [GitHub #10](https://github.com/Melaus123/Shared-Wastelands/issues/10), Steam Nov 16 + 0.4.2 notes. Partial.
- The [issue #10 log attachment](https://github.com/Melaus123/Shared-Wastelands/issues/10#issuecomment-7504859854) establishes the reset lineage and shows a successful server WELCOME on a later launch. The failing launch rotated out. The reporter used the localized Workshop build with two extra mods. Reproduce on vanilla first, then compare that configuration and collect the exact failed transition.
- **Severity, complexity, dependencies:** P0 / M / S01,S02,N02.
- **Implementation and suspected cause:** `ui.cpp` press/load stages; `store_main.cpp::OnPreload`, `StartProgressWrite`; `preload.h`, `loadlatch.h`. Start-up progress and profile/load stages have distinct readiness conditions. The reset/rename sequence can reach a different stage from a withheld area response. 0.4.2 addressed a missing-area join hang.
- **Reproduce:** Delay one preload reply, then suppress it. Separately reset, enter reset world, restart, rename both worlds, host original (#10). Capture stage and world key.
- **Implementation and acceptance:** Surface aged stage and cancel/retry safely; bound waits that can never finish. Each failure returns actionable UI without committing another world or leaving a phantom server.

## S04 Purchased houses disappear after reset

- **Evidence and status:** [GitHub #6](https://github.com/Melaus123/Shared-Wastelands/issues/6). Open report.
- **Severity, complexity, dependencies:** P0 / L / B05.
- **Implementation and suspected cause:** `ui.cpp::PanelResetConfirmed`; `worldreset.h`, `worldkeep.h`; `build.cpp::BdKeptDrain`. Reset retention has a separate capture/replay path from ordinary building saves. The large-versus-small distinction could be classification or a nonmatching key on replay. Source alone does not identify which.
- **Reproduce:** Buy one large and one small city house, furnish each, reset with keep buildings, then load the reset world on A and B.
- **Implementation and acceptance:** Trace capture and replay by stable purchase key and keep the parent town association. Both houses and their ownership return exactly once; original world remains intact.

## S05 Mining and machine jobs do not restore

- **Local partial fix e350484.** Reproduced changed guest job handles on standard iron and copper. See TEST_VALIDATION.md and orejobs.h. The manual refinery retained its target. Other machinery, custom deposits, cross-PC profiles and Steam checks remain open.

- **Evidence and status:** [GitHub #9](https://github.com/Melaus123/Shared-Wastelands/issues/9), 0.4.5/0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / B02,B05.
- **Implementation and suspected cause:** `items.cpp::JobTargetNote`, `JobTargetWordsHere`; `joblog.h::JobTargetKind`, `piecerec.h`. Building work state and a worker's job target are different data. Job diagnostics distinguish unresolved handles. Persisting machine state does not establish that natural ore target identity survives reload.
- **Reproduce:** Assign ordered iron, copper and refinery jobs to one client worker. Save, restart both processes and reload the zone twice.
- **Implementation and acceptance:** Restore with stable target keys, defer absent targets until area-ready, dedupe job slots. Original priority order returns with no invalid targets or duplicate jobs.

## S06 Building ownership lost after restart

- **Evidence and status:** Steam Nov 29 + 0.4.5 notes. Upstream claims narrow fix.
- **Severity, complexity, dependencies:** P0 / L / B05.
- **Implementation and suspected cause:** `build.cpp::BdKeptDrain`; `pieceowner.h`, `bldgrec.h`, `piecerec.h`. The piece record and actual engine owner/outpost must agree after materialization. 0.4.5 claims persistence but later reports mention client ownership and combined reset/team cases.
- **Reproduce:** B builds and buys property, A and B restart server/client in reversed order. Compare actual engine owner ID, stored owner and effective permissions.
- **Implementation and acceptance:** Reconcile owner before enabling interactions, with stable identity across reconnect. Ownership stays the same for both restart orders, including a legacy-world fixture.

## S07 Multiplayer save locations inconsistent

- **Evidence and status:** Steam Dec 6 author reply. Acknowledged upstream.
- **Severity, complexity, dependencies:** P1 / L / S02.
- **Implementation and suspected cause:** `store.cpp::SaveRootDefault`; `crashwatch.cpp::KenshiSaveRoot`; `datadir.h`, `worlddir.h`, `u8path.h`. `SaveRootDefault` gives a configured root precedence and only queries the engine once the title screen or gameplay is up. World-server records use the world directory and are not discovered by the engine save picker. The author confirms no unified location yet.
- **Reproduce:** Run isolated instances with engine default and custom roots, including spaces and non-ASCII. Record all save/profile/world paths and restore a copy.
- **Implementation and acceptance:** Expose a read-only manifest of paths first; support opt-in migration with copy/verify/rollback. Old roots still load and a fresh profile has a deterministic location.

## B01 Teammates cannot lock doors or upgrade

- **Evidence and status:** Steam Dec 5/7 + 0.4.5 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / B05.
- **Implementation and suspected cause:** `build.cpp::detour_progress`, `DoorsKeptApply`; `doors.cpp`, `doorsync.h`, `thingaccess.h`. Replicating completed upgrades does not grant authority to initiate them. Separate the local engine eligibility check, remote permission verdict and owner apply outcome.
- **Reproduce:** Same faction, B locks and upgrades A's door/structure with A near, far and after rejoin. Repeat as a non-member.
- **Implementation and acceptance:** Use the existing base/team rules at request and apply time. Teammate actions converge; outsiders are refused and stale requests cannot change a new owner epoch.

## B02 Outposts and walls missing or invisible

- **Evidence and status:** Steam Nov 29/Dec 5 + [upstream PR #2](https://github.com/Melaus123/Shared-Wastelands/pull/2). Partial.
- **Severity, complexity, dependencies:** P1 / L / N02,B05.
- **Implementation and suspected cause:** `build.cpp::BdKeptWallGroupRead`, `BdKeptDrain`; `wallgroup.h`, `baseshow.h`, `recordfeed.h`. Map icons, wall-chain materialization and durable piece writes are separate. PR #2 concerns map display; the report also loses a physical wall after restart.
- **Reproduce:** B builds a wall chain with A out of area; bring A in; restart, repeat with the report's mod pack only after vanilla.
- **Implementation and acceptance:** Log piece key, record ACK, generation and live handle separately. Both copies see one outpost and complete collision/geometry after streaming and restart.

## B03 Shared storage and beds deny permission

- **Evidence and status:** Steam Nov 29 + 0.4.1 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / B05,I05.
- **Implementation and suspected cause:** `items.cpp::BoxAccessAllowed`; `bedmatch.h`, `bedhandoff.h`, `thingaccess.h`. Container authorization and bed matching use different paths. 0.4.1 covered certain storage actions, which does not establish access to beds after owner replay.
- **Reproduce:** A buys house; B uses chest and bed before/after restart and after leaving team. Repeat with B as builder.
- **Implementation and acceptance:** Align access reason and canonical owner on both paths, retaining bed occupancy arbitration. Teammates succeed per rules, former members are denied, occupancy is unique.

## B04 Outpost power desynchronizes

- **Evidence and status:** Steam Dec 7–8 + 0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / B02,B05.
- **Implementation and suspected cause:** `build.cpp::BdPowerGridPod`, `PowerNoteRecv`, `TbLiveNotePower`; `powerwire.h`. A piece can have correct writer state but no local grid association; delivered power, switch state and membership are distinct.
- **Reproduce:** Build supply, battery and load. Swap area owner, change switch, restart with partially charged battery. Record grid membership/readings before and after.
- **Implementation and acceptance:** Reconcile grid membership after building completion/materialization and owner handoff. One writer, no fuel double-spend, correct power without rebuilding.

## B05 Incorrect faction/property ownership

- **Evidence and status:** Steam Nov 29/Dec 7 + 0.4.6 notes. Partial. Upstream reports faction-label and founder naming fixes, while 0.4.6 users still report property-action denial.
- **Severity, complexity, dependencies:** P0 / L / S02.
- **Implementation and suspected cause:** `playerfaction.cpp`, `store_main.cpp::OnProfileFaction`; `factionkey.h`, `pieceowner.h`, `teamwire.h`. Server profile membership and engine faction handles have different lifetimes. A cached relation or stale owner ID can show team status while property commands deny.
- **Reproduce:** A/B join same team, transfer ownership where supported, reconnect in reverse order, then change membership while B is away.
- **Implementation and acceptance:** Introduce a shared owner-resolution diagnostic and reconcile by stable identifiers on load. UI and authoritative policy agree after restart and no privilege leaks across team changes.

## I01 Research books disappear

- **Evidence and status:** Steam Dec 7 + 0.4.1/0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / B03,I05.
- **Implementation and suspected cause:** `policy.cpp::detour_researchOperate`; `store_main.cpp::OnResearchBox`, `OnResearchTake`; `researchwire.h`, `bookshare.h`. Book removal, team credit and world-box save cross different handlers. An interrupted or duplicate operation can only be confirmed by correlating item counts and credit.
- **Reproduce:** Place counted books in A's bench; start research as B; cut connection before commit and repeat with concurrent research.
- **Implementation and acceptance:** Correlate spend, progress and refund under one transaction identity. Exactly one spend per successful research and zero net loss on abort.

## I02 Raw food disappears from campfires

- **Evidence and status:** Steam Dec 6. Open report.
- **Severity, complexity, dependencies:** P1 / M / B04,I05.
- **Implementation and suspected cause:** `items.cpp::BoxAccessAllowed`; `farm.cpp`, `build.cpp::BdKeptDrain`; `campwire.h`, `boxrec.h`. A pre-existing town campfire might be tracked as a persistent container but not have the cook writer or output route the player expects. Trace the actual input/output before attributing loss.
- **Reproduce:** Put 40 meat into a pre-existing Squin campfire on the client, compare with a new player campfire while host is near and away.
- **Implementation and acceptance:** Validate cooking eligibility before accepting input and record consumed/input/output transitions. Every unit is recoverable or accounted for as recipe output.

## I03 Trading becomes unavailable

- **Evidence and status:** Steam Dec 6 + 0.4.4/0.4.5 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / N07,I05.
- **Implementation and suspected cause:** `tradewin.cpp::TradeWinWorldTeardown` (player trade), `items.cpp::ItemsTradeCloseInventory` and `shopwire.h` (compare shop and inventory close paths); `tradewinguard.h`, `tradelock.h`, `tradebook.h`. Trade window state, session lock and transaction state can end on different events. Earlier fixes target stock rearrangement and interrupted transfers.
- **Reproduce:** Repeat sales until stall using NPC shop and travelling trader; disconnect owner mid-sale and reopen without restarting.
- **Implementation and acceptance:** Use existing close/timeout paths to retire stale locks and reconcile outstanding operations. Next trade works and held money/items balance.

## I04 Dropped items fail to replicate

- **Evidence and status:** Steam Dec 6 + 0.4.5 notes. Partial.
- **Severity, complexity, dependencies:** P1 / M / N02,I05.
- **Implementation and suspected cause:** `items.cpp::GroundApplyMove`; `grounddiff.h::DiffDecide`, `groundrec.h`, `groundshow.h`. The player-visible drop and canonical ground record are distinct. `DiffDecide` checks whether a live item already has a name or has been announced by a hook before emitting a diff add. A named/diff detection miss or area mismatch could explain an owner-only drop. Relaunch persistence does not establish immediate replication.
- **Reproduce:** With A/B in one cell, drop one item and a partial stack; repeat when B streams in late and after zone handoff.
- **Implementation and acceptance:** Log canonical drop identity through add/apply/visible. A and B converge to the same multiset, including late arrival, and pickup removes one stack from each view.

## I05 Item loss and duplication

- **Same-owner split restart verified locally on c3ce6f62.** On 3360057a the chest restored a split and recovery returned it again. Four became five. Replaying the preserved failure now keeps four through reload and retry. See [in-game evidence](TEST_VALIDATION.md) and tools/test_interrupted_box.cpp. Concurrent transfers and changes of writer remain open.

- **Local follow-up (3360057):** reproduced immediate loss of a lower-numbered return receipt when a full ledger was written. The scoped replay regression now passes. The broader report remains open for interrupted transfers across writer changes and late retries beyond the bounded history. See [validation](TEST_VALIDATION.md).

- **Evidence and status:** Steam Dec 6 + 0.4.5/0.4.6 notes. Upstream claims narrow fixes.
- **Severity, complexity, dependencies:** P0 / L / N07.
- **Implementation and suspected cause:** `items.cpp`, `store_main.cpp`; `itemescrow.h`, `itemreturn.h`, `takeone.h`, `endorder.h`. Upstream addresses partial stack duplication, interrupted trades and box-return during area handoff. These involve different transfer state machines and do not prove conservation for combined failures.
- **Reproduce:** Count item quantities and currency before transfer. Disconnect at each request/accept/commit boundary and replay duplicated/out-of-order delivery.
- **Implementation and acceptance:** Extend conservation assertions against existing ledgers and return paths. Each operation lands once or rolls back once, including restart with pending work.

## I06 Joining players inherit host hunger

- **Evidence and status:** Steam Dec 4. Acknowledged upstream.
- **Severity, complexity, dependencies:** P0 / M / S02.
- **Implementation and suspected cause:** `net/session.cpp` calls `ApplyOwnerHunger` with snapshot UID. The function in `medical.cpp` rejects absent or implausible values and UIDs currently owned here, then writes the spawned copy's medical fields and caches the values for the next tick. Incoming hunger therefore should not overwrite a correctly classified local UID. Check for a transient ownership classification or a misbound spawned handle before changing the writer, and compare initial values loaded from the engine save.
- **Reproduce:** Give host and client deliberately distinct hunger values, including same-named characters. Record before save, after join, first owner packet and offline/rejoin.
- **Implementation and acceptance:** Trace source UID, owner epoch and intended recipient before applying. Each owned character retains its own hunger within one tick of expected decay.

## C01 Released prisoner becomes invulnerable

- **Evidence and status:** [GitHub #8](https://github.com/Melaus123/Shared-Wastelands/issues/8) + 0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / B05.
- **Implementation and suspected cause:** `spawn.cpp::PoseApplyCage`, `CageOccupantWatch`, `CageNotCaged`; `cagerec.h`, `prisonwire.h`. Keeping caged characters does not prove release clears the engine restraint and mirrored combat state. Stale cage occupancy or retained combat flags are hypotheses.
- **Reproduce:** Capture Broken Model 30 near Black Desert and use Set Free as A, then as B. Repeat with remote area owner and immediately attack on both clients.
- **Implementation and acceptance:** Clear relevant caged state at the authoritative transition and confirm matching release generation. Target can take normal damage and old cage updates cannot rebind it.

## C02 Client eject-enemy order loops

- **Evidence and status:** [GitHub #5](https://github.com/Melaus123/Shared-Wastelands/issues/5). Open report.
- **Severity, complexity, dependencies:** P1 / L / C01.
- **Implementation and suspected cause:** `replicate.cpp::AiPlanSnapshot`, `handoff.cpp` plan transfer; `aiplan.h`, `carrycheck.h`, `carryhand.h`. Carry, drop and AI plan handoff are distinct transitions. A terminal drop may be replayed as an unfinished pickup task; no confirmed eject-specific defect identified.
- **Reproduce:** As client issue the normal eject order in a city with enemy on ground. Log plan/goal, holder, target UID and drop location for three cycles.
- **Implementation and acceptance:** Trace the engine completion signal before changing AI. Once ejected, target is released outside and action terminates; a lost authority change cannot restart a completed attempt.

## C03 Enemy pursuit/combat reactions inconsistent

- **Evidence and status:** [GitHub #1](https://github.com/Melaus123/Shared-Wastelands/issues/1) context, Steam Nov 29 + 0.4.4–0.4.6 notes. Upstream claims narrow fixes.
- **Severity, complexity, dependencies:** P1 / L / N01,N02.
- **Implementation and suspected cause:** `combat.cpp`, `replicate.cpp`; `fightchoice.h`, `npcsense.h`, `aiplan.h`. Recovery and target selection depend on authority and freshness separately from packet latency. Fixes for hit reaction and animation do not cover every pursuit case.
- **Reproduce:** Host then client hits an NPC, retreats through a zone boundary; repeat during area sync. Compare authoritative target, pursuit and visual reaction.
- **Implementation and acceptance:** Publish target/action progression with existing authority and instrument delay. Comparable pursuit for host/client with one damage outcome and no silent stalls.

## C04 Unique NPC missing

- **Evidence and status:** Steam Nov 27 + 0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P1 / L / C05,N02.
- **Implementation and suspected cause:** `worldstate.cpp::detour_checkUniques`, `WsUniqueMarkMade`, `ApplyRemoteUniqueState`; `store_main.cpp::LoadUniques`, `OnUniqueState`. The uniqueness ledger can suppress a spawn before the correct identity has materialized. Keeping squad identities is related but does not prove Savant exists.
- **Reproduce:** Fresh world and migrated fixture, send A then B to Savant's town in opposite order; repeat after unload/server restart.
- **Implementation and acceptance:** Distinguish known-dead/caged from missing-live in diagnostics. Live fixture yields exactly one canonical Savant and dead/caged fixture does not respawn him.

## C05 Incorrect town ownership and faction world state

- **Evidence and status:** Steam Nov 27/Dec 8 and 0.4.6 notes. Upstream claims town takeover and ownership convergence. The later comment concerns reset without Keep Relations, which remains open.
- **Severity, complexity, dependencies:** P1 / L / C04,B05.
- **Implementation and suspected cause:** `worldstate.cpp::ApplyRemoteUniqueState`, `townver.cpp::TvApply`, `relations.cpp::RelationsSendSnapshot`; `townverwire.h`, `worldrelwire.h`. Unique state, faction relations and selected town override may converge at different times. Reset flags also apply to stored state independently.
- **Reproduce:** Capture Valamon with specified Crab Raiders alliance in matched vanilla control and multiplayer. Compare town state on both clients before/after restart; also test reset without Keep Relations.
- **Implementation and acceptance:** Track causal town revision and apply it once after inputs settle. Both clients agree with a matched vanilla control and reset observes selected flags.

## C06 Raids missing or duplicated

- **Evidence and status:** Steam Nov 16/27 + 0.4.5/0.4.6 notes. Upstream claims fixes for offline-player raid bunching and named raid leaders, with missing visits and restart recovery still requiring verification.
- **Severity, complexity, dependencies:** P1 / L / N02,C05.
- **Implementation and suspected cause:** `store_main.cpp`, `store.cpp`; `raidrollrec.h`, `raidsquad.h`, `raidcamprec.h`, `loadraidstandin.h`. Raid schedules and spawned squads have independent durable representations. Restoring both without reconciling logical raid identity could create duplicates.
- **Reproduce:** Schedule a deterministic raid, take target player offline, stop/start server before and during attack, then reconnect two clients.
- **Implementation and acceptance:** Join schedule, squad and completion by raid ID and persist the terminal state. Exactly one expected encounter survives, with no duplicate schedule or surprise backlog burst.

## C07 Appearance and race mismatch

- **Evidence and status:** Steam Dec 1 + 0.4.5 notes. Upstream claims narrow fix.
- **Severity, complexity, dependencies:** P1 / M / N08.
- **Implementation and suspected cause:** `appearance.cpp::FirstBuildOwnerChanged`, `appearance_record.cpp::ApplyAppearanceRecord`, `spawn.cpp`; `worldrace.h`, `templatekey.h`. Engine spawn templates and later appearance application are separate. Stock clone birth was addressed in 0.4.5; missing or unsupported race records remain a separate case.
- **Reproduce:** Create nonhuman stock and modded-race profiles; join, inspect first rendered frame, reload zone, then test a missing required mod.
- **Implementation and acceptance:** Resolve appearance before rendering proxies where possible and report unresolved race definitions. Observers agree on race/sex/look without silently replacing a required race.

## N01 Multiplayer performance degradation

- **Evidence and status:** [GitHub #1](https://github.com/Melaus123/Shared-Wastelands/issues/1) (closed), Steam Dec 4. Partial.
- **Severity, complexity, dependencies:** P1 / L / instrumentation.
- **Implementation and suspected cause:** `command_channel.cpp` tick; `net/session.cpp`; `netthrottle.h`, `sendbound.h`, `pumpcarry.h`. Several main-thread drains and send queues share the frame. Low FPS and long authoritative-action latency are different measurements. The closed 0.3.1 issue does not establish 0.4.6 performance.
- **Reproduce:** Repeat one ten-minute route solo and with two peers, vanilla and then matched mods. Log frame p50/p95/p99, traffic, queue age and order-to-ack.
- **Implementation and acceptance:** Budget work at the measured hotspot. Under the same workload p95 input-to-authority latency improves against baseline without higher dropped authoritative updates.

## N02 World sync blocks interactive gameplay

- **Evidence and status:** [GitHub #1](https://github.com/Melaus123/Shared-Wastelands/issues/1) (closed) + 0.4.2/0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P0 / L / N01,S03.
- **Implementation and suspected cause:** `store_main.cpp::OnPreload`; `store.cpp::PreloadMirrorApply`; `recordfeed.h`, `aoifilter.h`, `preload.h`. Bulk area data and live events can contend for budget. Existing area-interest filters and preload gates address correctness and traffic, while queue age can still rise.
- **Reproduce:** Walk rapidly across zones on a throttled relay while another peer issues local commands. Sample applied live sequence, sync bytes and apply duration.
- **Implementation and acceptance:** Prioritize interactive updates in existing queues and incrementally apply bulk state where safe. Active-area commands meet the recorded latency budget while late areas still converge in order.

## N03 Game speed and pause desync

- **Evidence and status:** Steam Dec 6 + 0.4.1/0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P1 / M / N07.
- **Implementation and suspected cause:** `store.cpp::detour_userPause`, `detour_togglePause`; `worldsync.cpp::PauseSnapshot`; `clockmath.h`, `gpoptions.h`. Local menu pause and authoritative clock policy intentionally differ. A persistent skew after release, or a mode ignoring user requests, is distinct from expected local pause.
- **Reproduce:** Run each speed policy with A paused in menu, B requesting speed, then unpause, swap roles and reconnect.
- **Implementation and acceptance:** Label local pause separately and reconcile authoritative tick on resume. Each policy yields the expected world speed and bounded post-resume drift.

## N04 Hosting and joining are difficult

- **Evidence and status:** Steam comments + fork PR #1. Fork changes compiled at UI level.
- **Severity, complexity, dependencies:** P1 / M / N06,N08.
- **Implementation and confirmed cause:** `ui.cpp::PanelApply`, `PanelFriendPress`, `PanelPushFriends`; `net/steam_friends.cpp`; `steamfriends.h`, `accessrule.h`. The fork rechecks a selected host and rejects stale shortcut generations. The normal button had a separate failure path: refresh cleared the ID when the row vanished, and `PanelFriendPress` treated zero as permission to proceed with the saved address.
- **Reproduce:** Use a saved valid direct address for test server C. Select B's Steam session, have B stop hosting, wait for the row to disappear, then press JOIN without touching the address. Observe the chosen route. Also run two Steam accounts on separate networks through host/invite/accept, wrong password, denied allow list and busy double-click.
- **Implementation and acceptance:** Preserve Steam join intent when a selection expires, and switch to the direct route on explicit address input. Steam invite succeeds without IP entry. Protected worlds refuse unauthorized joins. The stale selection neither dials C nor acts on a different friend.
- **Fork fix and verification:** Refresh now removes only the highlight. A normal join press checks the retained Steam host and reports unavailability. A focused test with simulated Steam presence exercised an absent row, a returning host and an explicit switch to an address. Live two-player verification remains open.

## N05 Unreliable port detection

- **Evidence and status:** Audit request; community attribution unconfirmed. Unconfirmed.
- **Severity, complexity, dependencies:** P1 / M / N06.
- **Implementation and suspected cause:** `net/routerask.cpp::SsdpSearch`, `UdpAskRouter`, `net/homeaddr.cpp`, `upnp.cpp`; `routerwire.h`, `upnpplan.h`. An advertised interface or router mapping does not prove reachability from outside. Multi-adapter and stale mapping cases need separate observations.
- **Reproduce:** Test local bind conflict, LAN-only, unavailable UPnP and multi-adapter host. Verify from a second host on intended network.
- **Implementation and acceptance:** Report bound port, advertised address and reachability separately; Steam route remains available without UPnP. Direct route reports the actual failure reason.

## N06 Poor connection failure diagnostics

- **Evidence and status:** Audit request + fork PR #1. Partial.
- **Severity, complexity, dependencies:** P1 / M / N04.
- **Implementation and suspected cause:** `ui.cpp::PanelFriendPress`, `UiModsRefusalPoll`; `panelstatus.h`, `joinstage.h`, `storegate.h`. The UI has stages and refusal text, but timeouts can hide whether transport, lobby or profile stage failed. The fork adds a stale-friend message.
- **Fork fix and verification:** `store_main.cpp::AccessRefresh` now returns success after publishing parsed rules. A focused test compiled with v100 and covered first read, cache hit, changed rules, missing file, and simulated read failure with and without cached rules. The remaining diagnostics scenarios and live admission verification are open.
- **Reproduce:** Inject failure at transport connect, access check, profile and load. Also wrong password, version and missing mod.
- **Implementation and acceptance:** Display safe stage/reason and a next action. Each terminal case gives distinct UI, has no credential disclosure, and returns to a usable join screen.

## N07 Reconnection recovery

- **Evidence and status:** Steam Dec 6/9 + 0.4.4/0.4.6 notes. Partial.
- **Severity, complexity, dependencies:** P0 / L / S02,I05.
- **Implementation and suspected cause:** `net/relay_bridge.cpp`; `storelink.h`, `worldroles.h`, `peergone.h`, `queuejournal.h`. Transport loss, lease ownership and pending local records recover on separate schedules. Steam across a departed bridge differs from direct joins to a persistent server.
- **Reproduce:** Drop Steam mid-write; reconnect while host stays. Separately disconnect first direct client from a standalone server with two connected clients.
- **Implementation and acceptance:** Reattach durable identity and pending writes once, retire obsolete leases, and preserve the other direct client. Closed Steam bridge has bounded explicit failure.

## N08 Mod/version compatibility

- **Evidence and status:** Steam Dec 6 + 0.4.4/0.4.5 notes. Partial.
- **Severity, complexity, dependencies:** P1 / M / N06.
- **Implementation and suspected cause:** `net/steam_friends.cpp`, `ui.cpp::UiModsRefusalPoll`, `settings.cpp::OrderWriteAtomic`; `steamfriends.h`, `modorder.h`, `modlist.h`, `sigtable.cpp`. Plugin protocol, mod set/order and executable layout are independent compatibility checks. Same protocol can still have missing race/mod records.
- **Reproduce:** Use different mod release, missing required mod, order mismatch, allowed extra mod and supported executable variants. Check both Steam and direct.
- **Implementation and acceptance:** Fail before world mutation for incompatible inputs, show exact actionable difference, and keep existing allowed cases. Signature proof remains a build gate.
