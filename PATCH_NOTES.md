# Fork patch notes

These notes cover CTRL-ALT-E's fork of [Shared Wastelands by Melaus](https://github.com/Melaus123/Shared-Wastelands). Upstream history, licensing and attribution are preserved. Fork test releases are experimental; they do not certify every community report as fixed.

See [player patch notes](PLAYER_PATCH_NOTES.md) for plain-language explanations and benefits.

## sw-test-2026.12.12.1 — December 12, 2026

First numbered fork test prerelease, based on upstream 0.4.6. Includes the work through `223977e`; the release tag also includes these release documents. See the [GitHub release](https://github.com/CTRL-ALT-E/Shared-Wastelands/releases/tag/sw-test-2026.12.12.1) for the exact source tag, Windows ZIP and SHA-256 checksum.

#For plain-language explanations of the fixes and their benefits, read [the player patch notes](PLAYER_PATCH_NOTES.md).

## Hosting and joining

- Added guarded double-click/Enter actions for hosting a selected world, joining a selected Steam friend and inviting a selected friend, using the existing validated paths.
- Fixed a disappearing Steam host incorrectly falling back to a saved direct address.
- Fixed the missing success return in `AccessRefresh`.
- Preserved Steam networking, LAN/direct connections, passwords and access-list enforcement. Steam discovery and entry permission remain distinct.

### Save and world consistency

- Fixed exact-area creation-lease publication being rejected before the ordinary holder row arrives. Existing validation and authority checks remain.
- Fixed premature Q12 reload selection for a readable NPC platoon whose target container is not created yet. Real read/swap errors remain diagnosed.
- Fixed saves from different worlds sharing a display name contaminating the reconnect generation scan. Stable world identity and existing legacy-folder rules now apply. Already contaminated server books are not automatically repaired.
- No save-format or network-protocol migration is introduced.

### Development and testing

- Added a two-instance launcher with separate identities, save folders and disposable worlds, and configurable development build paths.
- Added regression fixtures, a read-only save-growth auditor, the complaint backlog, roadmap and validation report.
- Built the client/loader with Visual C++ 2010 x64/v100 and SDK 7.1. Server/installer binaries retain their previously verified builds with unchanged inputs. Package checks pass.
- Native suite: 2,423 tests, zero failures, two existing unavailable-fixture skips. Four launcher checks, 14 growth-auditor tests and the production-code regression fixtures pass. The area-state fixture passes 100 replacements and interrupted-write recovery cases.
- Local two-instance direct-network checks passed ten paired saves and a final full server/game restart. An interrupted fifth attempt was retried; this was not ten uninterrupted save/quit cycles. Final host key and server book agree at generation 16.

### Known limitations

- Steam discovery/invites/Internet relay still need separate-account testing. Use the identical fork package on both peers; the upstream runtime version remains 0.4.6 and does not identify this fork test build.
- Load-blocking save growth remains unconfirmed. The measured interval grew 10,236,178 bytes, mostly retained repair/checkpoint/previous copies. The server declined pruning after its Recycle Bin eligibility check failed; no backup deletion or compaction was added.
- Broader reconnect, same-process world reset/switching, shared-base, inventory and NPC reports remain open. Installing this package does not repair an already contaminated generation book.
- Use separate test game copies and disposable saves. The tests left the installed game and original saves unchanged.

See [VALIDATION.md](VALIDATION.md) for evidence and limits, [LOCAL_TEST.md](LOCAL_TEST.md) for the isolated launcher, and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) for priorities.
