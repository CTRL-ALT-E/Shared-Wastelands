# Shared Wastelands: private friend sessions

This is CTRL-ALT-E's fork of [Shared Wastelands by Melaus](https://github.com/Melaus123/Shared-Wastelands).
Upstream history and the [MIT license](LICENSE) are retained. See [third-party notices](THIRD-PARTY-NOTICES.txt).

## Test releases and patch notes

Download numbered experimental Windows packages from [GitHub releases](https://github.com/CTRL-ALT-E/Shared-Wastelands/releases). Read [PATCH_NOTES.md](PATCH_NOTES.md) for changes and known limitations. Both peers must use the same fork package; upstream runtime version 0.4.6 alone does not identify a fork build. [RELEASE_PROCESS.md](RELEASE_PROCESS.md) defines how future changes and packages are recorded.

For plain-language explanations of the fixes and their benefits, read [the player patch notes](PLAYER_PATCH_NOTES.md).

## Hosting and joining

1. Start Steam, sign in, and launch the same compatible Kenshi and Shared Wastelands versions on both computers. Use the same required mods and mod order.
2. Open **MULTIPLAYER**, then **HOST GAME**. Set your player name, select or create a world, and set a world password if entry should require one. Press **HOST**, or double-click the selected world.
3. From **HOSTING**, open **INVITE FRIENDS**. Select an online Steam friend and press **INVITE**, or double-click their row.
4. Friends can accept the Steam invite, or open **JOIN GAME**, select the hosting friend, and press **JOIN** or double-click their row. Enter the world password when requested.

Steam joins use the existing Steam networking relay and do not require entering an IP address or configuring port forwarding. Steam must be available to both games, and the host must remain available. A world server left running without its hosting game does not provide that game's Steam bridge.

**Discovery does not grant access.** Hosting advertises the world to Steam friends. A password and the existing world `access.txt` rules still govern entry; inviting somebody does not bypass either. This fork does not add an invite-only visibility switch or automatically alter access rules. Consult the format in [accessrule.h](src/common/accessrule.h) before changing a world's access file.

LAN and direct address connections remain available through the address and port fields. Their existing network requirements remain unchanged. Keyboard accept events use MyGUI's existing list event; Enter depends on list focus. Existing focus and Escape behavior are retained.

## Build a Windows test package

See [VALIDATION.md](VALIDATION.md) for build results and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) for the technical audit and regression priorities.

Build in this separate checkout. The client requires **Visual C++ 2010 x64 / v100** because it accesses Kenshi's C++ objects and standard library ABI. Supply a complete v100 toolchain, **Windows SDK 7.1** headers and x64 libraries, Python 3, PowerShell 7, and **Boost 1.60.0**. The plugin objects request the x64 v100 static Thread, System, Chrono and Date_Time libraries with the shared release CRT. Stage them under the Boost root's `stage\lib`. Ogre/MyGUI headers and import libraries, ENet, MinHook, and the compiled installer/server resources are already in the repository.

In PowerShell, set these paths to your development dependencies and read-only reference executable copies:

```powershell
$env:VC2010 = 'D:\Development\vc2010' # contains VC\bin\amd64\cl.exe and VC\include
$env:COOP_SDK = 'D:\Development\sdk71' # contains Include\Windows.h and Lib\x64\kernel32.lib
$env:COOP_BOOST = 'D:\Development\boost_1_60_0' # contains boost\
$env:COOP_EXE_1065 = 'D:\Development\references\kenshi-1.0.65\kenshi_x64.exe'
$env:COOP_EXE_1068 = 'D:\Development\references\kenshi-1.0.68\kenshi_x64.exe'
$env:GAMEMYGUI = 'D:\Development\references\MyGUIEngine_x64.dll' # copied from the test game for the import gate
cmd /c src\coop-plugin\build.bat
if ($LASTEXITCODE -ne 0) { throw 'Plugin build failed' }
# The plugin build also builds and checks the loader, and supplies the server's ENet objects.
cmd /c src\coop-store\build.bat
if ($LASTEXITCODE -ne 0) { throw 'Server build failed' }
cmd /c src\installer\build.bat
if ($LASTEXITCODE -ne 0) { throw 'Installer build failed' }
# Commit intended source changes first: the package gate requires a clean, attributable source tree.
pwsh -File tools\build-package.ps1 -Zip
if ($LASTEXITCODE -ne 0) { throw 'Package checks failed' }
python tools\check_names.py
if ($LASTEXITCODE -ne 0) { throw 'Package name checks failed' }
```

`VC2010` defaults to `C:\tools\vc2010`, falling back to installed Visual Studio 10.0 when unset. `COOP_SDK` defaults to its `SDK` subfolder, falling back to installed SDK 7.1 when unset. Explicit overrides are respected. Both executable signature proofs remain required; use the exact builds matching the address-table fingerprints, including the project's patched 1.0.65 reference. A different file must fail proof rather than silently skipping it.

Native build outputs stay under `src/`; verified packages go under `build/package/`. No build command above deploys into Kenshi or Workshop. Do not run a deploy script or Setup against your installed game during development.

## Install a successfully built package for testing

For testing alone on one Windows PC, see [the isolated two-instance launcher](LOCAL_TEST.md). It prepares separate game copies, identities and save folders without deploying to the installed game.

1. Use a separate test copy of your game and separate test saves/profiles. Configure the test game's save location so it cannot overwrite your normal saves; merely copying the game directory may still share user-profile saves.
2. Extract the verified ZIP. Run `Shared Wastelands/SharedWastelandsSetup.exe`, browse to that **test** Kenshi directory, and install. Setup copies the mod when necessary, installs the loader, and edits that test directory's `Plugins_x64.cfg`.
3. Enable **Shared Wastelands** in the test game's mod list. Both players need the same test package and required mods. Start a new disposable world and profiles for initial testing.
4. Follow the hosting/joining steps above and the two-player checklist in [VALIDATION.md](VALIDATION.md). Keep your normal game, Workshop installation, worlds, and saves outside this test setup.
