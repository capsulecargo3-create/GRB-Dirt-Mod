# Dirt Mod v1.6 - Ghost Recon Breakpoint

Dirt Mod restores native dirt, snow and wetness on clothing meshes that lack the expected weathering data. It uses the game's existing weather inputs and body-region information, so compatible modded clothing can respond without going through Blender or repacking patch01. The optional overlay supports intensity controls and eight individual equipment toggles.

This is the source inspection repository, not a complete installable download. It contains the portable overlay source, native weathering configuration, equipment hash categories, release manifest, installer source, and the authored Python and HLSL shader transformation stages. Compiled shader patches, game-derived texture data, original game archives, other mods, saves and executable binaries are intentionally not included.

## Overlay

Build DirtOverlayF12.cs with the Windows .NET Framework C# compiler, target winexe x64, referencing System.Windows.Forms and System.Drawing. Run with --self-test to check the 28 absolute configuration commands without sending inputs. The optional window uses F12 or Scroll Lock, sends control commands only on Apply with Breakpoint in the foreground, and does not inject code into the game or use networking. Run the game in borderless DX11 mode with compatible 3DMigoto. For a custom install path, set game-path.txt alongside the compiled EXE.

## Shader code

The build scripts are the historical transformation stages for inspection. They are not a self-contained rebuild: they require local game-provided input binaries, intermediate files, and the Direct3D compiler. The configuration and manifest detail the runtime settings and the exact release file paths and hashes. The optional HD HLSL scripts describe refinements to the original mud-crack mask. Manage-DirtMod.ps1 expects the separate release payload and is included here for review only.

## Verification and limitations

The v1.6 release and 2K/4K texture options were tested by the player on one modded Windows setup. The portable overlay passed offline command mapping and the release manager passed install, option switching, verification and uninstall in an isolated dummy game directory. Other setups and snow behavior are not guaranteed; unmapped clothing uses master settings.

This project is unofficial and is not affiliated with Ubisoft. No redistribution license for game assets is granted by this repository.
