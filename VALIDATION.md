# Validation report — December 11, 2026

## Isolated local save/reconnect test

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
