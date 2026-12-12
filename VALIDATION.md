# Validation report — December 12, 2026

## Save-integrity priority follow-up (`54d221c`)

The complaint/roadmap review prioritizes confirmed S02/N07 save/reconnect failures before general AI diagnostics. The initial S01 growth run found a real failure: the original disposable host key held generation 4, while a different world with the same display name held generation 7. `WorldGenScanKeys` accepted matching name OR ID, advertised the other world's 7 to the first server, and its correct generation-4 save was refused by the rollback guard. The guard was not weakened and no save/book numbers were manually edited. That contaminated disposable session and a full evidence copy are preserved; this preventive fix does not repair an already raised book automatically.

The scanner now uses the existing profile-folder identity/legacy policy. The production-function v100 fixture fails on the old scanner (foreign 99 adopted instead of own 4), and passes matching-ID/renamed-world, foreign-profile, legacy timestamp and missing-stamp cases on the fix. The real empty control world had both other same-name saves present, yet adopted generation 0, not 4 or 7.

**Build/checks:** v100 native suite 2,423 tests, zero failures, two existing unavailable-fixture skips; address scan 570 files/zero hits; layout, 171 MyGUI imports and import/export gates passed. The unchanged-input signature-proof stamp remained valid and was reused, not recomputed. Client and loader rebuilt; server/installer inputs are unchanged and their previously verified binaries remain. The expanded real area-state fixture passed 100 replacements, growth/shrink truncation, exact payload/base recovery, torn temporary writes, newer flushed temporary recovery and older temporary rejection. Fourteen Python audit tests pass, including explicit lock handling, atomic replacement while hashing, stable-read/scope guards and baseline preservation.

**Engine control:** ten paired saves completed through the save hooks (20 acknowledged requests), followed by a full server/game restart and successful loading of both latest profiles. Each loaded one owned character with no roster conflict, its correct faction and 1,000 cats. The host adopted its own generation 8 after the earlier interruption and 15 after the final restart. After final graceful exits, the host key and server book both held generation 16. The fifth pair was interrupted by window closure and retried after a user-authorized restart; this is not ten uninterrupted save/quit cycles. The corrupted original test session was not forced to load. The healthy control session is the launcher default.

**Measured growth:** from the warmed-up control baseline to the tenth completed pair, file data increased by 10,236,178 bytes across 451 additional files. The interval includes the interrupted attempt/restart and normal running-world changes; it is not a constant-payload or per-save leak rate.

| Attribution tier | Net byte increase |
| --- | ---: |
| Server repair copies | 5,771,259 |
| Private record checkpoints | 906,581 |
| Previous versions | 447,413 |
| Live data, including logs and new records | 3,110,925 |

The server explicitly logged that pruning was skipped because its Recycle Bin eligibility check failed. Sixteen repair directories remained after the final exit despite the nominal cap of ten; this is the existing preserve-backups fallback, not newly introduced compaction behavior. The exact eligibility subreason was not narrowed. Live data also grew, including 26 additional squad-format payload files in the world store. This does not establish duplication, a leak, or the reported load-blocking S01 bloat. S01 remains open; an affected fixture and the full ten save/quit-cycle scenario remain required.

`tools/audit_save_growth.py` records size/count/hash attribution without changing measured files. Live samples explicitly counted three known process locks as metadata-only; save/record read failures were never waived. Windows reads share delete/replace access. Final stopped samples were fully content-readable with zero metadata-only files. Running samples are individually stable file reads, not an atomic whole-world snapshot. Raw snapshots, logs, interrupted-run evidence and the preserved server copy stay local under `../local-test/verification/save-growth-20261212/`.

Final installed-game/user-data inventory and original save/configuration hashes matched their separate before-test baseline (zero differences). Test processes are stopped. The temporary empty C: helper directory was removed; development remains on D:. Steam/Internet sessions, same-process world switching/reset carry, broader NPC/base/inventory behavior and long-term growth remain unverified. These results close only the confirmed cross-world stamp-candidate defect, not the broader complaint rows.


## Creation-lease publication and Q12 follow-up (`6cd7090`)

Two specific causes are fixed; the broader save/NPC backlog remains open. `AfHolderStep` was allowed to save a server-leased area, but the nested ordinary writer gate could reject it before its holder row arrived. An exact-area grant now spans only that synchronous lease save and unwinds on exceptions. File validation, stale-copy checks, EMPTY-first-copy refusal and the server's lease/base admission remain. Separately, a readable NPC platoon without a target container was routed to immediate reload and reported as Q12. That state now follows the existing engine read/swap hook; real read failures and missed swaps remain diagnosed.

**Offline/build evidence.** The v100 suite passed 2,423 tests, zero failures and the same two skips (unavailable real squad fixture and upstream report unpacker). Existing writer/wake tests now cover these cases, and the stale-map wiring assertion still requires the stale-map argument plus the exact-area lease check. `python tools/test_store_faults.py` compiles production wake wiring, lease scope and writer decisions with v100; it passes. `--baseline-wake` fails the first null-target assertion against the committed pre-fix wake block. The fixture also checks other-area/inactive-scope refusal, restoration on exceptions, ordinary no-holder refusal, filled containers and actual read failure. Four launcher safety checks pass.

The release client and loader rebuilt successfully. Both signature proofs reproduced all 863 rows; the address scan reported 570 files, zero hits and no stale allows; layout, all 171 MyGUI imports, dependency and export gates passed. The server rebuilt using its supported same-build suite-pass flag after that suite passed. Installer inputs are unchanged, so the previously verified installer is retained. Package assembly/table/hash gates passed. The tested plugin SHA-256 is `C6615193DEAA89B3DF700FAC6ED5DFC4269A61C1DA779B8E700C3A7512E15044`, identical in both test copies, source output and package.

**Engine evidence on one PC, direct local networking.** The existing isolated session loaded Molly/Nameless 1 and Gynn/Nameless 2, saved both through the normal multiplayer save hooks, and exited normally. After restarting both games and the server, both original identities and save folders were recognized. Each save loaded one owned character with no roster conflict, retained its faction and 1,000 cats, and both players were visible from both perspectives. Logs reported money/research/map/faction restoration. The host logged 28 completed NPC engine reads in the first run and 32 after reconnect; all six complete post-exit logs below contained zero Q12 faults, area-publication faults and missed swaps.

| Run | Host / client Q12 faults | Host / client publication faults | Host / client completed NPC engine reads |
| --- | --- | --- | --- |
| Existing profile load and save | 0 / 0 | 0 / 0 | 28 / 0 |
| Full server/game restart and reconnect | 0 / 0 | 0 / 0 | 32 / 0 |
| Separate fresh world | 0 / 0 | 0 / 0 | 0 / 0 |

In the separate fresh world, four nonempty creation-lease uploads used the new lease writer path (report counters: host holder-mine 27, holder-other 0, ladder 0, link-down 0, lease 4). The first area was sent with base 0; the server stored it and returned an echo sequence (base 5 on its next save). Area files existed on the server. The client still recorded 18 holder-other refusals and no unauthorized lease writes. Both fresh profiles saved and exited normally. This is positive first-area publication evidence, not a stress test of lease loss, every handoff or world reset.

All test processes were stopped. The original disposable session is again the launcher default, and the fresh session remains available separately. A separately captured current protection baseline matched after testing: zero installed-game/user-data inventory differences and zero original-save/root-configuration hash differences. The older preparation baseline was retained, not replaced; it already reflected intervening normal-play changes before this run. A temporary empty C: directory needed by the inspection helper was removed; development data remains on D:.

Raw logs, profile backups, current before/after protection snapshots and summaries are local under `../local-test/verification/area-q12/`, excluded from Git. The copied games required acknowledging a Steam warning and the normal launcher; no installed-game repair or replacement DLL download was used. Existing M4 startup and D1/M2/M6/P034/P046 replication/AI diagnostics remain. Steam discovery/invites/Internet relay, shared bases, item conservation and extended persistence have not been established by this run. No broader community issue is closed on this evidence.

## Prior isolated local save/reconnect test (`484b153`)

The two-instance launcher in [LOCAL_TEST.md](LOCAL_TEST.md) was exercised with the Windows package from `484b153`, independent game-data copies, player identities, profile environments, save roots and disposable world data. Both players were visible together. Both profile saves completed through the existing save hooks, and both games exited gracefully. After a full server/game restart, the original profile keys resolved to their own folders, each one-character squad loaded without a roster conflict, and Molly/Nameless 1 and Gynn/Nameless 2 retained their separate characters and 1,000 cats. Both were visible together again. Restoration logs also reported research, map and faction restoration; those subsystems were not exhaustively tested.

The final protection check passed: source installation/user-data file inventory unchanged, original save/root-configuration hashes unchanged, distinct identities and no filesystem links in the copied game trees. All test processes were stopped after graceful game exits. Four offline launcher safety checks passed. No native source or packaged binary changed for this launcher addition, so the native suite/build was not rerun for it.

This is a local direct-network persistence smoke test, not evidence of Steam friend discovery or Internet multiplayer. Initial gameplay logs contained area-publication faults; reconnect logs contained Q12 NPC container faults and movement/replication diagnostics. Those remain unresolved, and no broader gameplay defect is marked fixed. See the local-test instructions for reproduction and limitations. The earlier no-live-test statements below describe the prior build/audit stages.

## Steam join and access refresh follow-up

The normal Join action now retains the Steam selection when refresh removes its row. It refuses an unavailable host and switches to the address route only after an edit or paste. The server returns success after reading or restoring its access rules, so the caller can apply those rules to admission.

The native offline suite ran 2,423 tests with zero failures and two existing skips. Both new regression checks passed. `python tools/test_join_access.py` exercised the production join and access refresh functions using scripted Steam, widget and file-read responses. It passed loss and return of a host, a deliberate address switch, first read, cache hit, changed rules, missing file, and read failures with and without cached rules. The pre-fix Steam refresh failed the scripted case. The pre-fix access refresh failed compilation with C4715 treated as an error.

The fresh server build succeeded and no longer emitted C4715 for `AccessRefresh`. These checks do not execute Kenshi or establish live Steam admission, so the isolated two-player checklist still applies.

## Native build retry and technical audit

The audit uses the extracted v100 x64 compiler, Windows SDK 7.1 and Boost 1.60. The SDK 7.1 media and Boost source archive matched their publishers' checksums. Both signature inputs were copied from the user's Steam installation into the development folder. The 1.0.65 reference came from the RE_Kenshi subfolder. Both matched all 863 address rows and passed all cross-checks.

The loader built with its import and export checks passing, and the updated UI translation unit compiled. The native offline rerun reported 2,421 tests, 0 failed and 2 skipped. The unavailable upstream-only report unpacker now has a separate check from the mandatory area tests. The other skip is for a real-world squad fixture. A new area-file regression fixture passed repeated replacement and torn-write recovery. See [BUG_BACKLOG.md](BUG_BACKLOG.md) and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

The first full client link revealed four Boost static library directives emitted by `coop.obj`. I compiled Thread, System, Chrono and Date_Time using the source lists from their Boost 1.60 Jamfiles, the extracted v100 x64 compiler and the shared release CRT. The local Boost.Build bootstrap could not find its project file, so the workspace script `deps/boost_1_60_0/compile-v100-libs.bat` performs the four compiles and archives. The client resumed at the original link step using the existing compiled objects, and passed the MyGUI check (171 imports), import allowlist and export gates. The loader built again and passed its checks.

The first server link failed with LNK1123 at resource conversion. The retry used the locally installed VS2010 SP1 x64 `cvtres.exe` copied into the development toolchain, and linked successfully. Its build warns that `AccessRefresh` has a path without a return value. The backlog records this finding and a reproduction under N06.

The installer built after its own offline suite rerun (2,421 tests, 0 failed, 2 skipped) and passed the Windows system DLL dependency check. The client, loader, server and installer builds did not launch Kenshi or perform a live multiplayer test.

The remaining sections document the initial attempt before the toolchain and executable copies were available.

## Baseline inspection

Started from fork `main` at `4a61fbe` on branch `codex/private-friend-sessions`, using a full Git clone. No `AGENTS.md` was found in the checkout or checked user/desktop parent locations. No upstream history was rewritten, and `LICENSE` remains unchanged.

Source inspection found existing Steam rich presence, `+mpjoin steam:<id>` launch/callback handling, Steam relay-to-local-server bridging, friends lists, invites, version checks, mod compatibility checks, connection progress/cancellation/timeouts, password retry prompts, and server-side access-list enforcement. These are source findings, not evidence of a successful live session.

## Source changes and review

- MyGUI `eventListSelectAccept` now queues world, friend, and invite actions. On the guarded UI tick, actions check the active screen, current list generation, selected-row bounds, and existing busy/load guards. Hosting refreshes the selection through the existing world-pick path; shortcuts use the existing host/join/invite paths. Join shortcuts also honor the normal button's availability rule.
- Friend joins require a freshly readable Steam row rather than falling back to stale cached host data. Unavailable hosts produce an actionable message and refresh request. Network loss after this check still uses existing timeout handling.
- Invite presses re-read the current online friend list and match the selected Steam identity; hosting must still be active. Missing friends produce a useful status instead of retaining an old success message.
- Idle help explains double-click actions, direct/LAN joining, and the distinction between Steam discovery and access control.
- Toolchain/SDK/reference executable paths are configurable. Package source defaults to its own checkout. Missing reference files are reported individually with a failing proof result, without a Python traceback.
- Added the missing generated-output ignore rules and package notices assembled from existing license texts, including upstream attribution. The package's stale-binary, clean-source, hash, licensing, table, loader, and development-build checks remain in place.

Save formats, world/profile storage, gameplay simulation, protocol numbers, password validation, access rules, and Steam visibility policy were not changed. No installed game, Workshop item, or existing save was modified or launched by this work.

## Address-table check

`python tools/check_tables.py` passed: two tables with the same 863 rows, every row having a signature.

## Hardcoded-address check

`python tools/scan_hardcoded_rva.py` passed: 570 files, zero hits, eight allowed entries, zero stale allow entries.

## Package regression checks

`python tools/test_build_package.py` passed all 10 tests. Its first run exposed the missing `.gitignore` rule for the server binary; that was fixed. Tests use synthetic binaries in temporary trees and do not establish native build or game compatibility.

## Signature-proof configuration check

`python tools/test_build_configuration.py` passed both tests. Both configured missing reference files produce failure, and repeating a stamped proof cannot turn that failure into a cached success. No pass stamp is written. Explicit unavailable compiler/SDK overrides are refused rather than silently replaced with installed paths, including paths containing spaces.

A separate source check found 67 unique named UI action values, all present in the existing duplicate-code guard. This does not replace compilation or the native offline suite. `git diff --check` passed with carriage returns treated as line endings for the existing CRLF sources.

Actual proof against both game executables remains blocked because the reference executable copies are absent. The proof's parser/rank self-test passed; that is not the full executable proof.

## Windows native build attempts

All four existing build entry points were attempted: client plugin, loader, world server, and installer. Each refused at environment setup because **Windows SDK 7.1 headers are missing**. The installed SDK 7.1 directory contains a readme, without the required Include/Lib tree.

The discovered x64 compiler is Visual C++ 2010 SP1, file version `16.00.40219.01`, under `C:\Program Files (x86)\Microsoft Visual Studio 10.0\VC`. A separate attempt to compile three existing pure Steam-friend test functions with that compiler failed in its own `intrin.h`: **`ammintrin.h` is missing**. This is an incomplete v100 development installation. That diagnostic attempt did not reach linking or execute tests; no newer compiler was substituted.

To unblock the build, supply a complete v100 toolchain/header installation and SDK 7.1 x64 libraries/headers through `VC2010` and `COOP_SDK`. Boost 1.60.0 is also absent from this checkout and must be supplied through `COOP_BOOST`. Supply both exact game reference copies through `COOP_EXE_1065` and `COOP_EXE_1068` for the mandatory signature proof. These are prerequisites, not claims that later compilation is guaranteed to succeed.

The full native offline suite did not run. Client, loader, server, and installer binaries were not built. **No Windows test package is available.** Package assembly and shipped-name validation cannot pass without those binaries. Local build diagnostics are kept in `build/validation/` and excluded from Git.

## Live two-player testing

Not performed. UI appearance, list-focus/Enter behavior, live Steam callbacks, relay connectivity, and gameplay have not been verified in-game.

After a gated native build succeeds, test with two separate Steam accounts on separate computers and disposable data:

1. Host/join/invite with both buttons and double-click; check sorted lists, empty selections, refresh during selection, repeated accept while connecting, cancellation, reset in progress, and already-connected clients.
2. Stop the host or take a selected friend offline before and after the action. Verify no different row is acted on, no direct-address fallback occurs, and the remaining timeout/error path is useful.
3. Accept Steam invites at the title and while already in a world; test launch-from-invite. Verify no IP entry or port forwarding is required for normal Steam sessions.
4. Join with wrong/correct passwords, a different protocol, and missing/reordered mods. Confirm the existing specific refusals and recovery prompts.
5. Verify allow-list and block-list refusals also apply to Steam invites, while discoverability remains separate. Repeat a LAN/direct join.
6. Save/reload the disposable world and profiles on both machines, reconnect, and compare characters and existing gameplay behavior. Keep normal saves untouched.
