# Shared Wastelands development roadmap

The [bug backlog](BUG_BACKLOG.md) tracks upstream evidence, source paths, reproduction steps and the acceptance criteria for all 33 reported behaviors. Work on the existing Steam relay, world server and ENet paths. Gate changes on identifiable symptoms and retained compatibility with supported save formats.

## Current priority decision — December 12, 2026

`BUG_BACKLOG.md` is the complaint tracker. Hosting/joining remains the product priority; its outstanding Steam-account tests remain required. For work reproducible alone, prioritize confirmed P0 save/reconnect defects before general movement/AI diagnostics:

1. **L03 / S02 / N07:** stop same-name worlds from contaminating each other's save generations. This was reproduced while preparing S01 measurements; preserve rollback enforcement and existing evidence.
2. **S01 / S03 / S07:** attribute growth to live data versus retained generations/logs, verify interrupted-write recovery, and measure actual load stages. Do not introduce compaction without a measured mechanism.
3. **B05 then S06/B01–B04/S05:** establish durable ownership before testing shared-base permissions and jobs.
4. **I05 / N07:** conservation and reconnect idempotence alongside the relevant base/inventory scenarios.
5. **N01/N02 and C01–C07:** movement/AI diagnostics become immediate only if they block the higher-priority scenarios; otherwise follow persistence and ownership work.

The first S01 live-control attempt stopped because L03 refused the host load. The preventive L03 fix now passes production regressions, build gates, an engine identity-isolation check, ten paired saves and a final restart in a separate healthy control. Already poisoned books remain preserved rather than rewritten. The growth interval identifies retained repair/checkpoint copies and a recycling-eligibility refusal; it does not establish load-blocking bloat. Next, investigate S01/S03 with an affected fixture and complete ten save/quit cycles, then durable base ownership. General AI work still follows the higher-priority persistence scenarios.

## 0. Establish a build and capture a baseline

- Use the workspace v100/SDK 7.1 and Boost 1.60 setup. Run the existing native offline suite, both game signature proofs, import/export checks and package checks before session tests.
- Fix the public-checkout build blocker independently. Keep the area record and report ZIP-layout assertions mandatory. Run the report-unpacker integration assertion when that tool is present and report a skip for its absence.
- Run the smallest smoke test with a disposable world and two accounts. Record join stages, selected route, profile identity match, record generation and write/ack reason. Publish redacted summaries, not game executables or personal data.
- Record single-player and multiplayer frame times separately from network action latency. Use a common timestamp and scenario for before/after comparisons.

The local save/reconnect baseline exposed L01 (creation-lease publication) and L02 (NPC activation before target-container creation). Address these focused faults before expanding shared-base tests; require native regressions, fresh-world lease publication and a full save/server/game restart test. Keep broader save, NPC and base reports open.

## 1. Make private friend sessions dependable

Start with N04, N06 and N08, then N05 and N07. Exercise the existing draft PR's buttons and list shortcuts first. Confirm Steam invite, direct/LAN fallbacks, wrong password, stale friend, denied access and version/mod refusal. Keep discovery and world entry independent. Log the last successful join stage and terminal reason without exposing passwords or credentials. Validate reconnect using an interrupted join, an interrupted write and a persistent direct server with another peer still connected.

**Exit criteria.** Two separate accounts complete host, invite, join and rejoin without IP entry for Steam sessions. LAN/direct tests pass. Busy/stale selections affect no other row. Negative cases provide the correct reason, and access rules apply to both routes.

## 2. Protect save data before changing its layout

Prioritize S01–S03, S07, S04 and I05. Capture affected world fixtures with identifying data removed. Instrument byte/count changes by record kind across repeated saves and isolate an actual growth mechanism. Record engine, world-server and profile paths. Keep existing readers and identifiers, then add copy/verify/rollback to any migration. Run failure injection at write, replace and restart boundaries. Preserve last-good generations, including checksums and tombstones. Rehearse reset/rename and imported profiles on copies before changes ship.

**Exit criteria.** Known old fixtures reopen unchanged, failed write/migration leaves a recoverable version, profiles reconnect to the correct world, and every reachable stage finishes or offers safe cancellation. Confirm a growth fix against measured affected and control fixtures.

## 3. Stabilize shared bases

Resolve B05 before its dependent symptoms. Verify which stable profile and faction own each engine handle and durable piece. Then cover S06, B01–B04 and S05, testing ordinary and purchased structures, walls, storage, beds, power and jobs. Reuse current team access and piece writer concepts. Keep a single authoritative writer and deny actions under outdated authority.

**Exit criteria.** Both perspectives agree on owner, geometry and permissions across streaming and a restart. A teammate can perform allowed actions, unrelated players are denied, and jobs/power settle without rebuilding the base.

## 4. Reconcile inventory, combat and persistent world state

Start with I05 and N07 for conservation and idempotence, followed by I01–I04 and I06. Then tackle C01–C07 using captured transitions for cage release, eject, health, unique NPCs, raids and town state. Compare vanilla behavior for gameplay semantics. N01–N03 run throughout these phases. Change queue scheduling only where measured frame or latency problems justify it.

**Exit criteria.** Transfers conserve items and money under handoff/retry. Characters retain identity and state across reconnect. A controlled unique NPC, claim, capture and raid sequence converges across peers and survives restart exactly once. Measurements show improvement on the same workload without loss of required state.

## Regression strategy

- **Run existing offline coverage first.** `src/coop-test` already tests profile/area layouts, ground replay, inventory return, team policy, clock decisions and protocol helpers. `tools/test_build_package.py` checks packaging with synthetic inputs. `tools/test_build_configuration.py` checks missing build inputs. Record exact counts and reasons for skips.
- **Extend tests with failing fixtures once the defect is isolated.** Add serialized read/replay/migration and duplicate-delivery cases to the existing offline suite. Synthetic tests should use actual parsers and apply decisions, including older formats, missing records, reordered events and interrupted writes. An assertion that only scans for a symbol is insufficient to prove a gameplay fix.
- **Run the backlog's engine scenarios with two players.** Steam callbacks, MyGUI input, world loading, property handles, AI completion and race rendering require the real engine. Existing dev-only diagnostic levers can help capture phases. Package verification uses a release build.
- **Close a row only after its before/after evidence is attached.** Record the failing fixture or reproduction, pass on the proposed fix, preserved behavior on an adjacent case, test limitations, and release/commit used. Keep issues open when only a related upstream release note exists.
