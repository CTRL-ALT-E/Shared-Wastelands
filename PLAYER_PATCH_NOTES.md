# Player patch notes

These notes explain the changes in CTRL-ALT-E's experimental fork of Shared Wastelands, originally created by Melaus. They describe confirmed fixes; broader reported problems are still being investigated.

## Test version 2026.12.12.1 — December 12, 2026

[Download the Windows test version](https://github.com/CTRL-ALT-E/Shared-Wastelands/releases/tag/sw-test-2026.12.12.1). Both players should use the same package.

### Finding your friends is easier

You can double-click a world to host it, a hosting friend to join them, or a friend to invite them. Enter also works when the list has keyboard focus. These shortcuts use the same checks as the existing buttons.

**Why it helps:** fewer steps to start playing together. Steam friend sessions still use the existing Steam connection system; LAN and direct connections remain available. Passwords and access rules still apply.

### Joining a friend will no longer send you to an old address

If the Steam host disappears while you are trying to join, the game now reports that the host is unavailable instead of trying a previously saved direct address.

**Why it helps:** the game will not silently try a different connection from the one you selected. Ask your friend to host again, then retry.

### Reconnecting to same-named worlds is safer

Two different worlds with the same name could confuse the save checks and make a correct save look too old to load. The game now checks which world a save actually belongs to.

**Why it helps:** another world's save should no longer cause this particular reconnect refusal. This prevents new occurrences; it does not automatically repair a world already affected by the problem.

### Fixed one cause of newly loaded areas failing to synchronize

A player given permission to save a newly created area could be refused by a second permission check before the area-owner information arrived. That specific conflict is fixed.

**Why it helps:** the initial area save can reach the server through its intended path. This does not mean every report of invisible walls or missing buildings has been fixed.

### Fixed one unnecessary NPC reload/error path

Some saved NPC groups were treated as needing an immediate reload before the game had finished preparing them. They now continue through the normal loading path.

**Why it helps:** avoids the confirmed premature reload decision and its misleading Q12 error. Missing unique NPCs and broader combat/AI problems still need separate tests.

### Other reliability work

A missing result in the access-rule refresh code was corrected. Existing password and access-list rules remain enforced.

For people testing alone, an optional launcher creates two separate test game copies, player identities and save locations. It was tested without changing the installed game or normal saves.

### What still needs testing

- Steam invites and Internet sessions between two separate accounts.
- Large-save growth and infinite loading. We measured backup accumulation, but have not proved or fixed the reported load-blocking growth.
- Building ownership, teammate door/storage/bed permissions, power and restored jobs.
- Item loss/duplication and broader NPC, combat and world-state reports.

Two games on one PC successfully saved and reconnected in local tests. That is useful evidence, but it is not proof that every multiplayer situation works. Use separate test copies and disposable worlds while this remains experimental.

For technical evidence, see [VALIDATION.md](VALIDATION.md). For detailed changes, see [PATCH_NOTES.md](PATCH_NOTES.md).
