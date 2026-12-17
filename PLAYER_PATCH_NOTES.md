# Player patch notes

## Guest mining orders - local test build only

Guests can resume standing jobs at the same standard iron and copper deposits after reconnecting, even when Kenshi changes the deposit's internal number. The mod remembers confirmed targets on that PC and repairs the existing orders in place. Priority stays the same. If a mining order was already broken before this update, you may need to assign it once more while the deposit is loaded.

Two local games kept all four jobs in order after a reconnect and a full restart. This change covers standard iron and copper deposits only. Custom mines and general machinery still need separate testing.

## Separate follow-up after 2026.12.17.2

Keep Buildings now stops before resetting if it cannot read an existing building list from an earlier reset or its recorded progress. This protects property still waiting to load. Close any program holding the file open or recover a valid copy before trying again.

## Local candidate after December 17

- Fixed a case where reloading after two interrupted transfers from different stacks in the same chest could give you extra items. Recovery now checks each stack separately and returns only the missing units when the saved counts match. Verified with automated tests. Same-slot conflicts and changes of chest owner are outside this fix.
- Fixed a case where using Keep Buildings again before a purchased city house had loaded could turn the house and its furniture into a player outpost. The server now respects the previous reset's outpost list when it can read it. This does not restore property already missing from a save.

## Taking items together (local test results)

Two local players took iron plates from the same stack while one transfer was delayed. All eight plates were accounted for after recovery and again after retrying. We also saw a late response temporarily put an extra plate in a player's inventory. It disappeared when the games checked the transfer again. If a transfer times out, let both inventories settle before moving the item again.

These are test results for the existing build. Changing which player manages the chest during recovery passed automated checks only.

## Shared chests after a restart (local test build)

Fixed a case where taking part of a stack and quitting together mid-transfer could create an extra item on reload. The game now checks whether the chest already put the missing items back before returning them again.

We replayed the same interrupted save in two local games. All four iron plates were accounted for, two in the chest and two with the guest. Trying again moved exactly one plate. This check covered a chest that stayed with the same owner. We still need to test a change of owner and a session between two Steam accounts.

## Interrupted chest transfers (draft)

Fixed a case where a full chest history could forget a newly returned item immediately. If the confirmation went missing, a retry could ask the game to put the same item back twice. The local regression now counts one placement across three attempts. The full-history case still needs an in-game check when responsibility for the chest changes players.

## Shared outpost checks - December 16, 2026 (draft)

In a local two-player test, a teammate unlocked and relocked a new gate. Both players saw the same upgraded wall and the wind generator turn off and back on. After both players and the server restarted, the gate stayed locked and the upgraded wall appeared once. The host switched off the generator while the guest was away. On returning, the guest saw it off and could unlock and relock the gate. These are local test results. We still need to try upgrading from the guest's screen.

The firewall prompt did not return during this test. Both copied games still showed a Steam error even with Steam open. These results cover local connections only.

## Local testing - December 16, 2026 (draft)

The solo test server now listens only on your PC. Two consecutive server tests passed without a firewall prompt observed. The test launcher checks Steam and both game copies before starting. We haven't confirmed a fresh game launch without the Steam error yet. Normal multiplayer hosting is unchanged.

## Shared buildings under review - December 16, 2026 (draft)

The chest and bed worked for both players in the local house test. When we checked the next save, only the guest's copy still listed which house they belonged to. We haven't seen either item disappear or confirmed a permissions problem. We're checking the next reload before changing how buildings are saved. Player-built gates, upgrades and power still need in-game testing.

## Shared base after reconnecting - December 16, 2026

Two local players saved, closed both games and the server, then returned to the same house in the Hub. They were still teammates with **Base access** set to **Owner only**.

- Both players opened the door. The guest requested a lock, the host closed the door, and both saw it lock. The guest unlocked it again.
- Both opened the chest and took one loaf each. Both games showed the same count after each turn, from four to three to two.
- Both used the same bed in turn. The other player saw the sleeping animation, and both games showed the bed free afterward.

These checks passed on the existing build. No permission changes were needed. The next check is the same sequence with two Steam accounts.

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

This candidate has not had a new two-player Steam invite/relay session. Populated Steam friend lists, Internet hosting, broad mod combinations, reset/import gameplay, and shared-base permissions over Steam need further acceptance testing. Local engine-handler tests are not proof that every multiplayer situation works.

Use a disposable game copy and world for this test patch. No save-format migration or automatic cleanup of recovery copies is included. Existing upstream history, licenses and attribution are retained.
