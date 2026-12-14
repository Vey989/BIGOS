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


## BIGOS 0.7 additions
- Original Xbox ROM detection through Xemu. Put ambiguous `.iso` files in a folder named `Xbox` or `Original Xbox`; `.xiso` and `.cci` images are recognized by extension.
- Xemu launch uses its DVD image argument (`-dvd_path`).
- In-app updater: open Settings and choose **SPRAWDŹ I ZAINSTALUJ AKTUALIZACJĘ**. It downloads Python source files from the repository's `main` branch, then asks you to restart BIGOS. It does not replace settings, ROM folders or the virtual environment.
- Menu audio prefers pygame/SDL_mixer for playback, with Qt Multimedia as fallback. The settings page displays playback errors when the audio backend cannot start.

The updater requires an internet connection and access to GitHub. Updates are installed only after the user presses the update button.
