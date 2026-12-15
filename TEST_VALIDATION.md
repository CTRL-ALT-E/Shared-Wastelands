# Windows test validation

This candidate contains the profile-recovery, failed-load cleanup, ownership-read retry and native Host/Join menu changes described in PLAYER_PATCH_NOTES.md. No save-format or networking-architecture rewrite is included.

## Actual engine evidence

The final Windows plugin was installed only into an isolated game copy with disposable profile data. In one running Kenshi 1.0.68 process, the ordinary Host world action encountered an exclusively locked old-name profile index after a world rename. The actionable refusal remained visibly on screen after connection cleanup. No new empty profile store appeared. After unlocking the file and acknowledging the notice, the same Host action recovered the same profile without restarting: one character, 1,000 cats and the recorded research, map and faction data. The disposable save completed and the game/server exited normally.

Host collapsed/Manage world expanded were inspected at 1128 x 634 render size (1130 x 665 including window chrome). Host, Manage world, Advanced, Join and direct-address controls were inspected in a separate UI-only launch at the launcher's minimum supported 1024 x 768 mode. Helper text did not overlap the management buttons. A requested 640 x 480 mode was rejected by the launcher before engine launch; it is not claimed as tested or supported here. Extreme overflow geometry is fixture-tested; below-minimum render modes and scrollbar interaction are not engine-verified.

Automation invoked existing guarded widget events and the real Host/load/save/quit handlers. These are real in-engine UI and persistence observations, not a mouse-only end-to-end Start.cmd acceptance test. No new Steam invite/relay or two-player session ran on this candidate.

## Native and build checks

- Visual C++ 2010 x64, Windows SDK 7.1 and Boost 1.60 retained.
- Native suite: 2,423 tests, zero failures, two existing optional-evidence skips (t802_real_squad_files, t1402_report_unpacker). The unchanged suite inputs were compiled with v100; the executable was run again against final source after the UI changes.
- Production-path regressions: renamed-store selection, 25 take/refusal/request-cleanup scenarios, locked/partial index reads, interrupted own-record replay, failed-load lease release, ownership/cache recovery and join/access guards pass.
- New regressions reproduce both missing notice publication and the stale-welcome cleanup failure on pre-fix revisions. Final publication, repeated refusal, acknowledgment, successful-welcome cleanup and busy/other-notice controls pass.
- Compact packing: 247,500 cases, including 40,535 minimum-row overflow cases; the control viewport ends before the measured helper/status band and the native list retains a header plus a readable row. Folded-address/host/reset/busy enable guards pass.
- Client, loader, server and installer built/linked. Layout checks, 572-file RVA scan (zero hits, eight allowed, no stale entries), all 174 MyGUI imports, loader and client export/dependency gates pass. Signature proof reused its valid unchanged-input stamp; it was not represented as a fresh executable-wide proof.
- Final UI-only rebuild reused verified unchanged object inputs and retained all link/import checks; server and installer source inputs are unchanged from their passed build. Package freshness, payload hashes, manifest and ZIP checks pass on the tested candidate and are repeated for the public release artifact.

## Limits

Real Steam friend discovery/invites/relay, two active players on this exact package, broad mod compatibility, reset/import gameplay and shared door/storage/bed permissions remain unverified. A local load/retry success does not close all reconnect, save-growth or gameplay reports. No real saves, retail/Workshop installation, active mod order or system audio/display settings were changed. Private raw evidence is retained locally and is not part of this branch or package.


## Portable release artifacts

The v100 MyGUI/Boost headers embed eight absolute diagnostic filenames (four narrow and four UTF-16 labels). A strict build step converts only those known standalone .rdata labels in both encodings to repository-relative filenames without changing any executable bytes, addresses, section layout, assertions or exception checks. Eight regression cases cover exact fixed-size edits, idempotence, refusal of unexpected/executable strings, signed images and invalid images. Import/export checks pass after normalization. The normalized payload itself repeated the real visible-refusal/same-session-recovery and both resolution checks described above.

Manifests retain the exact source commit and relative payload sources, without the machine-local checkout folder. All ten package fixture tests pass, including stale binary, missing file and corrupted-copy refusals. No private raw evidence or proprietary game/SDK files are included in the release package.
