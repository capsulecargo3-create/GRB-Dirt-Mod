# The Dirt Mod v1.7 - Ghost Recon Breakpoint

Dirt Mod restores native dirt, snow and wetness on compatible modded clothing, using existing game weather inputs and body-region data. The v1.7 update replaces the separate v1.6 Windows tray overlay with an integrated 3DMigoto menu. No new DLL or external EXE required. F12 opens/closes, arrows and Enter adjust settings, and mouse clicks work if the underlying game cursor is visible. Edit DirtMenu.ini to change the F12 keybind. Settings apply immediately via the existing v1.6 persistent variables.

This is the source inspection repository, not a complete installable download. DirtMenu.ini and DirtMenuVS/PS.hlsl are the native menu source, and Build-DirtMenuAtlas.ps1 generates its original menu art. The old DirtOverlayF12.cs remains as historical v1.6 source and is not needed to install v1.7. The shader transformation code, weather configuration, equipment hash categories, manifest and installer source are here for inspection; they rely on locally extracted game-provided inputs and intermediate files. No full game archives, executables, game-derived texture or shader binaries, saves, or third-party mod assets are published here.

## Installation overview

Install the separate release ZIP using compatible 3DMigoto and DX11. Copy the contents of Payload into the game directory (or use the included installer), and optionally copy one HD pack into modCustomUI. Press F12 to open the in-game settings menu. The manager expects the release payload; it is included here for source review only. Mouse input can also reach the underlying game menu, so use keyboard navigation when in active gameplay.

## Validation and known issues

The integrated menu works in-game on the author's Windows setup. Both HLSL stages passed D3DCompiler validation. The v1.6 weather shader binaries are unchanged; the v1.7 menu is additive. Some custom meshes remain unaffected in-game, despite weathering correctly in the preview menu. Some equipment shares draw IDs or has unmapped IDs, which can limit individual slot toggles. Snow and other setups aren't guaranteed. No redistribution license for game assets is granted here. This unofficial project is not affiliated with Ubisoft.
