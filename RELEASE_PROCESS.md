# Fork release process

Maintain [PATCH_NOTES.md](PATCH_NOTES.md) and the plain-language [PLAYER_PATCH_NOTES.md](PLAYER_PATCH_NOTES.md) alongside behavior changes. Player notes must explain what changed, why players benefit and which related reports remain unverified. Record the user-visible change, confirmed defect, regression evidence and remaining limits. Update [BUG_BACKLOG.md](BUG_BACKLOG.md), [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) and [VALIDATION.md](VALIDATION.md) when their evidence or priorities change. A related fix does not close a broader unverified report.

## Version identity

Use `sw-test-YYYY.MM.DD.N` for fork test prereleases, increasing N for each package released on the same date. Never replace a published tag or overwrite its assets; corrections require a new version. This is a fork artifact identifier, separate from upstream's runtime version and the network/save-format versions. Do not change protocol or compatibility numbers merely to label a test ZIP. Require the same fork package on both peers.

Commit and push source and documentation changes directly to the existing feature branch. Do not create or update pull requests unless the user explicitly requests one. The existing PR is not part of the delivery workflow. Publish a new numbered GitHub prerelease whenever a new verified Windows test package is delivered. Do not rebuild or invent a binary version for documentation-only changes. Keep unfinished/unverified build attempts in the validation report, without a successful-release claim.

## Required release steps

1. Update patch notes, evidence and known limitations. Use the required v100/SDK toolchain and run checks appropriate to the change. Identify retained unchanged binaries, skipped checks, cached signature proofs and real engine tests separately.
2. Commit source and documentation. Build the ZIP from the clean source tree using `tools/build-package.ps1 -Zip`. Preserve its manifest, license notices, checks and commit-based filename. Never include game executables, raw saves or private logs.
3. Record the ZIP SHA-256 and verify the packaged DLL matches the tested output. If runtime source changed after testing, rebuild and rerun the affected checks before releasing.
4. Push the feature branch. Create a new GitHub prerelease in CTRL-ALT-E/Shared-Wastelands targeting the exact package source commit, attach the ZIP plus a SHA-256 checksum file, and include the relevant patch notes, installation link, validation and limitations. Mark it prerelease, not latest stable. Do not merge main or publish Workshop content.
5. Record the current release link, package commit/checksum and validation in the release notes. Verify the remote branch contains the intended commits, the remote tag resolves to the manifest's source commit, asset names/sizes match and the checkout is clean. No pull-request step is required.

Keep development, evidence and package outputs on D:. Test using [LOCAL_TEST.md](LOCAL_TEST.md); do not deploy into the installed game or use normal saves. Full two-account Steam testing remains a separate acceptance gate.
