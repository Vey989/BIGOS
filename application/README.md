# BIGOS 0.6 preview

BIGOS is an original Linux game hub prototype for Linux Mint and other desktop Linux systems.

## Install on Linux Mint
1. Extract the BIGOS repository archive.
2. Open the `application` folder.
3. Right-click in the folder and choose **Open in Terminal**.
4. Run:
   ```bash
   chmod +x install.sh
   ./install.sh
   ```
5. Launch **BIGOS** from the applications menu. The installer creates an isolated Python environment and a desktop-menu entry.

The installer may ask for your Linux password to install system libraries. It does not run BIGOS as root.

## Included in 0.6
- One-command Linux installer, isolated virtual environment and desktop-menu shortcut.
- More thorough ROM scanning through nested directories in common ROM folders and user-selected folders.
- PS2 serial-code and known-title hints, plus explicit PS2/PSP/GameCube/Wii folder detection.
- Steam libraries from the standard locations and secondary Steam library manifests.
- A new, softer original synth ambience generated locally on first launch.
- Improved directional controller navigation, with focus movement, stick dead zone and button activation.

## Notes
- Put ambiguous `.iso` files in a clearly named folder such as `PS2`, `PSP`, `GameCube` or `Wii`. BIGOS cannot reliably identify every disc image from the extension alone.
- Steam games launch through Steam. ROMs need the corresponding emulator installed (native package or Flatpak).
- The installer installs Python dependencies and a few Qt runtime libraries. It does not install Steam or emulators.
- The controller is read through pygame/SDL. Button layouts can differ between controllers and Linux drivers; test with the actual pad.
- Heroic/Lutris integration, controller remapping/vibration, ROM cover art and automatic updates are not included yet.
- BIGOS uses original console-inspired styling and original music, not copied Sony startup audio or interface assets.
