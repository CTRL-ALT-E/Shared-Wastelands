# Two-account Steam smoke test

## Shortest pass with a friend

Use the same normal multiplayer build on both test PCs, with separate disposable profiles, matching mods and two signed-in Steam friends. Do not use the loopback-only lab server or its disabled relay settings. Compare package IDs as described below. Stop if either game reports direct only.

1. **Host** a new password-protected world and allow the friend if using a list. Stay in the world. Send a Steam invitation.
2. **Guest** accepts the invitation, enters the password and loads one new character. Confirm both players see each other. Note the guest name, money and one stack count.
3. **Guest** exits normally and waits for the save to finish. Keep the host online. Reopen, refresh the Steam friend list, join the same host and choose the same profile. Check the recorded values and one guest in both rosters. Stop on any unexpected new-character prompt.

Record invite receipt, first join, returning profile and connection route separately. Invite delivery, friend discovery and the remote rejoin require the second signed-in player. Only claim relay if diagnostics confirm it. QuickCheck covers local protocol checks without a friend. The longer checks below are optional for this first pass.

## Extended checks

Use two Steam friends on separate PCs, disposable installs and new saves. Keep normal saves and Workshop subscriptions out of this test. Both players should have the same supported game version, identical mod package and matching active mods in the same order.

1. **Compare builds.** Run `python tools/check_friend_build.py "<test game folder>" "<extracted package>/PACKAGE-MANIFEST.txt"` for each copy. Compare the printed package IDs. Matching IDs cover the multiplayer package, not other mods.
2. **Host privately.** Create a throwaway world and set a temporary password. Allow the guest if using an access list. Steam discovery does not grant access. Set the world's mod list using **Use my mods for this world** and set **Different mods** to **Rejected**. Without a saved list, a mismatch may go unchecked.
3. **Find and join.** Use Refresh and select the host under Join. Try a wrong password once and then the correct one. Verify that the wrong password grants no entry. Test an invite separately. Neither path should require a public address.
4. **Check rejection.** In the disposable guest copy only, reverse two safe optional test mods and restart that copy. Verify the order warning before loading. Restore the order, restart as required, and retry with the host still running. Repeat with one missing optional mod. Keep the exact original packages for rollback.
5. **Check continuity.** Save both profiles. Record character names, money, one counted stack and position. Have the guest exit normally, then rejoin the same world and profile via Steam while the host stays. Check both rosters, balances and item counts, no extra profile and no duplicate guest. Save and reopen once more.
6. Record pass/fail per step, build IDs, elapsed join time and any exact message. Keep raw logs local and redact passwords, addresses and Steam IDs. Stop on unexpected new-profile prompts or missing data. Confirm the actual connection path from diagnostics before claiming relay coverage.

Local comparison: `python tools/test_join_server.py` after a Windows server build runs two ENet test clients against disposable world folders. It checks protocol and mod admission, retry, saved-profile markers and slots. The server uses a loopback-only listener with router mapping disabled. These clients do not run Steam, simulate inventory or load Kenshi saves.

## Shared base follow-up

With Base access set to Owner only, confirm that the guest cannot open the host's chest before joining the team. Form a team, place four loaves in the chest, save and restart both games and the world server. Rejoin without inviting the guest back to the team. Take turns opening the same door, locking and unlocking it, taking one loaf each and sleeping in the same bed. Compare the lock state, remaining two loaves and vacant bed on both screens. Then leave the team and check that private access is revoked.
