# Player patch notes

## Local guest checks - December 16, 2026

- If a world requires matching mods, a missing mod can stop the join before your profile loads. In our game test the message named the missing mod. After the host corrected the test world's list, the guest could retry without restarting. Changing installed mods may still require a restart.
- After saving, closing Kenshi and joining again, the guest returned to the same character and money. No extra profile appeared.
- We added repeatable tests for different multiplayer versions, missing or changed mods, reversed load order and reconnecting. Hosts who allow different mods can still let a guest in with a warning.

These are local checks of existing behavior. No gameplay or save changes were needed. Steam invites, relay connections and two live players still need [a two-account test](STEAM_TEST_CHECKLIST.md).

## Windows test patch - safer recovery and clearer multiplayer menus

### Saves and reconnecting

- If your saved multiplayer profile is temporarily unreadable, joining now stops safely and shows an explanation you can act on. The message stays visible after the failed connection closes.
- Closing the program holding that file and trying the same world again starts a fresh recovery attempt. The game keeps the existing profile records instead of creating an empty replacement folder for a renamed world.
- A failed load now releases the temporary area reservations it acquired, so a world that never finished loading does not keep those areas reserved. Rapid retries also clear the previous attempt's loading state.
- Ownership lookups retry incomplete reads and refresh when the game's assigned network slot changes. This is a narrow consistency fix; shared doors, storage and beds still need dedicated gameplay testing.

### Hosting and joining

- Join leads with Steam friend worlds. Direct-address joining remains available in an expandable section for LAN and manual connections.
- Host keeps the selected world and password easy to find. Port and keep-running controls are under Advanced; Rename, Reset and Delete are grouped under Manage world with their existing confirmations.
- The experimental notice is smaller and stays out of multiplayer dialogs. Primary actions are easier to distinguish from secondary and disabled buttons, while retaining Kenshi's native style.
- Expanded controls reserve space for the explanatory text. Small control areas can scroll rather than overlap the helper paragraph or management buttons.
- Steam discovery and access are separate: being discoverable to friends does not restrict entry. Existing passwords and player-access lists remain enforced. This patch keeps the existing Steam networking and invite paths.

### What was verified

- In an isolated game, a locked renamed-profile index produced the visible actionable refusal. After unlocking it, the same running game recovered one character, 1,000 cats, and saved research, map and faction data. No empty replacement store appeared; the disposable save and normal exit completed.
- The real Host and Join handlers and menu layouts were checked locally. Host was visually checked at the reported 1128 x 634 render size and the launcher's minimum supported 1024 x 768 mode. Expanded Manage world and helper text do not overlap; Join, direct-address and Advanced controls remain accessible.
- Windows v100 builds and 2,423 native tests passed, with two existing optional-evidence skips. Focused production-code regressions cover failed reads, request cleanup, repeated notices, ownership lookups, interrupted record writes, menu enable guards and compact layout bounds.

The downloadable package uses portable build labels and manifests; private development paths are excluded. Diagnostic checks and build freshness checks remain enabled.

### What remains untested

This candidate has not had a new two-player Steam invite/relay session. Populated Steam friend lists, Internet hosting, broad mod combinations, reset/import gameplay, and shared-base permissions need further acceptance testing. Local engine-handler tests are not proof that every multiplayer situation works.

Use a disposable game copy and world for this test patch. No save-format migration or automatic cleanup of recovery copies is included. Existing upstream history, licenses and attribution are retained.
