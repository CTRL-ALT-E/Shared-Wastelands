# Solo two-instance test environment

## Fast default

Run **QuickCheck.cmd** in the prepared local lab. From a build checkout with the v100 environment set, the equivalent is `python tools/test_join_server.py --staged-server "<lab>\Host\Game\mods\Shared Wastelands\SharedWastelandsServer.exe"`. Omit the staged argument to check the compiled server directly. Rebuild after server source changes. The quick check verifies the staged binary, reuses a matching compiled probe and runs the actual server against fresh disposable worlds. It needs neither Kenshi nor Steam. No test results are cached.

For engine tests use **Preflight.cmd** then **Start.cmd**. Keep both copies open for related ownership, gate, storage and bed checks. Wait for both plugin signals before loading. Record a guest reconnect separately. For persistence proof, save and exit both games and use **RestartAfterQuit.cmd** to drain the server and start a new pair before checking the same keys. A quick check cannot replace this step. Release candidates still require the full native suite, engine checks, builds and package validation.

## Game launchers

Use the workspace launchers in `../local-test/`. Run them as your normal Windows user, outside an agent sandbox. PowerShell 7 (`pwsh`) is required. The game copies use the existing system runtimes; preparation does not install software or change the system environment.

- **Start.cmd** starts the disposable world server and two windowed games.
- **Status.cmd** shows the processes and recent plugin logs.
- **Stop.cmd** stops only processes recorded by the launcher.
- **NewWorld.cmd** creates a new session after Stop. Previous sessions are retained.
- **Verify.cmd** compares installed-game and existing-save inventories with the preparation baseline.

The Host and Client each have a full game-data copy, an independent player ID, a process-local profile environment, and game-local saves. The copied game's User save location=0 setting selects its own Game/save directory. Each session has separate mod data and a disposable server world. UDP ports 27770 and 27771 use loopback client addresses with router mapping disabled.

Use **Preflight.cmd** before Start. It checks both copies against the installed Steam game, the Steam client and x64 runtime, app ID overrides, local saves and the server build. Start runs the same checks automatically. If a check fails, resolve it before retrying. The launcher never starts Steam or changes accounts. A passing preflight cannot guarantee Steam login or support for simultaneous game copies. In the paired outpost run, both direct-start copies displayed Steam dll error even with an active Steam client. QuickCheck avoids game startup entirely. If Kenshi reports a Steam error, stop and inspect Status instead of repeatedly starting it.

Keep the staged server at the same path across sessions. The local launcher requires a server built with `--loopback-only` support. The switch binds the world server to 127.0.0.1 and disables router mapping. Start checks the Windows UDP endpoint before launching either game. Do not grant public or private network access for these tests. For a game-free check, run `python tools/test_join_server.py` from a configured Windows build tree. Add `--staged-server <path>` to exercise a byte-identical staged server twice.

On the first run, enter NEW GAME in the Host copy, create a character, and enter the world before doing the same in the Client copy. The launcher configures the connections and separate profiles; reaching the title screen does not itself load a character. Choose different character names so each perspective is easy to identify. Use Alt+Tab to switch windows. Resume both games if either is paused.

On later runs, load `Solo Lab - Multiplayer - Lab Host` in the Host copy first. Then load `Solo Lab - Multiplayer - Lab Client` in the Client copy if its existing profile has not already loaded automatically. A client can report that the operator is not in the world while the host is still at the title screen. Wait for the host to finish loading before retrying. Keep the original player IDs in `local-test.json`; replacing them creates different players.

To retain progress, exit each game through its normal menu and wait for it to close, then use Stop to stop the standalone server. NewWorld requires the test processes to be stopped; it retains earlier worlds and saves. It creates a different world identity, so it is a fresh-world test rather than a reconnect test. No automatic deletion is provided.

The games use the verified Windows package selected at preparation. The source installation's runtime injectors and installed mods are excluded. Only Shared Wastelands is selected in the copied mod lists. Workshop content is not copied or managed by the launcher. The roughly 25 GB game copies contain proprietary game data: do not commit or redistribute `local-test/`.

## Prepare another machine

From the repository run PowerShell 7 with tools/local-test.ps1, -Action Prepare, and -GameSource naming the installed Kenshi directory. Preparation requires the locally built release package at `build/package/shared-wastelands/Shared Wastelands` and about 25 GB for both asset copies. Use `-PackageSource` to select another verified package folder. The source game is read for copying. Prepare refuses to overwrite a prepared environment. NewWorld creates another disposable session and keeps the two player IDs.

The other supported actions are Start, Stop, Status, NewWorld and Verify. Stop terminates the disposable processes and can discard unsaved changes. Save through the game before stopping when testing persistence. Verification covers file paths, sizes and write timestamps in the source installation and existing user data. It also checks content hashes for existing saves and root game configuration files.

This environment exercises local direct networking. Steam friend discovery and real relay connectivity require independent Steam accounts and a separate integration test.

## Verified on December 11, 2026

Using the Windows package from commit `484b153`, two independent Kenshi 1.0.68 processes connected to the standalone local server. The host played Molly (Nameless 1); the client played Gynn (Nameless 2), and each saw the other player. Both requested saves reported FINISHED, through the existing save hook and profile-folder redirect. Each game then exited through its normal multiplayer exit path.

After stopping and restarting the server and both games with the same session, both original profile keys and save folders were recognized. Both loaded their own one-character squad without roster conflicts, retained their distinct characters and factions, restored 1,000 cats, and saw each other again. The restoration logs also reported success for research, map and faction data. This is a single full-restart smoke test, not a comprehensive test of those subsystems or long-term save integrity.

The original installation/user-data inventory and existing save/configuration hashes matched the preparation baseline after the final graceful exits and server stop. Four offline launcher checks passed (`python tools/test_local_test.py`): syntax, fresh-session isolation/data retention, refusal to prepare over an existing environment, and refusal to stop a process whose recorded executable is outside the test root.

The gameplay logs were not error-free: the initial run reported area-publication faults, and the reconnect run reported Q12 NPC container faults and host-side movement/replication diagnostics. These require separate investigation; this test establishes basic profile save/reconnect only. Steam discovery, invitations, Internet connectivity, buildings, inventory integrity, and extended gameplay remain unverified. Local raw logs are retained in `../local-test/verification/` and are not committed.

## Fault-fix rerun (`6cd7090`)

The current package fixes the scoped creation-lease writer conflict and the Q12 first-read decision. The existing Molly/Gynn profiles saved and reconnected after a full game/server restart with the same identities, one owned character each, their factions and 1,000 cats. Both saw each other. Across the two saved-world runs, the host completed 28 then 32 NPC engine reads with zero Q12 faults and zero missed swaps.

A separate empty session published four nonempty leased areas through the new exact-area path; the server acknowledged the initial upload, and the client retained its ordinary holder-other refusals. Both new profiles saved. All six full test logs contained zero area-publication and Q12 faults. The original disposable session was restored as the default; the fresh session and raw evidence remain under the local test folder. Current installation/save protection comparisons passed without resetting the historical preparation baseline. See [VALIDATION.md](VALIDATION.md) for reproduction, remaining diagnostics and the limits of this smoke test.

## Save identity and growth follow-up (December 12)

`54d221c` prevents generation adoption from another world that has the same name but a different ID. The older contaminated disposable session is preserved for evidence; its guard is not bypassed. The launcher currently selects the healthy control session, whose latest host save/book both hold generation 16 after ten completed paired saves, restart verification and graceful exit. Those pairs include a retried interruption; the broader ten save/quit-cycle growth scenario remains pending.

Use `tools/audit_save_growth.py snapshot --root LABEL=PATH --out SNAPSHOT.json` for size/count/hash attribution and `compare BEFORE.json AFTER.json --out COMPARISON.json` for changes. Add unique root labels for the actual selected profile folders, private data and server world. Roots must be disjoint and identical across comparisons; outputs must be outside measured roots and cannot overwrite input snapshots. The tool never compacts, deletes or repairs save data. Snapshots contain private local paths: review before sharing.

Stop games/server for authoritative samples. If measuring live, `--allow-exclusive-locks` records metadata only for unreadable `server.lock` and `in-use.lock`; the report explicitly marks incomplete content coverage. It never waives unreadable save/record files. Other concurrent/unreadable files or links make the sample incomplete (exit 2). Live sampling does not create an atomic whole-world checkpoint. Readers permit the game's atomic replacement operations on Windows.

Run `python tools/test_audit_save_growth.py` for the 14 audit checks. Load the configured v100 environment before running `python tools/test_world_gen_scan.py`; `--baseline` deliberately fails against the committed old scan. The extended `src/coop-test/audit_area_regression.cpp` must run in an empty disposable fixture directory; it refuses an existing area/temp file. See VALIDATION.md for the observed growth attribution and remaining limitations.
