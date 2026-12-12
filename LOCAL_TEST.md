# Solo two-instance test environment

Use the workspace launchers in `../local-test/`. Run them as your normal Windows user, outside an agent sandbox. PowerShell 7 (`pwsh`) is required. The game copies use the existing system runtimes; preparation does not install software or change the system environment.

- **Start.cmd** starts the disposable world server and two windowed games.
- **Status.cmd** shows the processes and recent plugin logs.
- **Stop.cmd** stops only processes recorded by the launcher.
- **NewWorld.cmd** creates a new session after Stop. Previous sessions are retained.
- **Verify.cmd** compares installed-game and existing-save inventories with the preparation baseline.

The Host and Client each have a full game-data copy, an independent player ID, a process-local profile environment, and game-local saves. The copied game's User save location=0 setting selects its own Game/save directory. Each session has separate mod data and a disposable server world. UDP ports 27770 and 27771 use loopback client addresses with router mapping disabled.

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
