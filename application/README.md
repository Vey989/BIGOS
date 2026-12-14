# BIGOS 0.5 preview\n\nThis build is a test preview; please report controller and ROM scan results.

BIGOS is an original Linux game hub prototype for Linux Mint and other desktop Linux systems.

## Included in 0.5
- Automatic Steam library discovery, including secondary Steam libraries listed in libraryfolders.vdf.
- Automatic ROM discovery in common folders, including ~/Pulpit/roms and ~/Desktop/roms.
- Add your own ROM folders in Settings → Library and controllers. Selected folders are remembered.
- ROMs are still listed when their emulator is not installed; BIGOS marks the emulator as unavailable instead of silently hiding the games.
- Console-folder detection for PS2, PSP, GameCube and Wii, plus title-based hints for selected games such as Gran Turismo 3/4.
- Improved controller focus navigation for Home, Games and Settings, with stick dead-zone and repeat protection. Primary button selects; secondary button returns Home.
- Steam cover art lookup, animated background effects and original generated ambient music; custom music remains selectable.

## Install / update
Install dependencies in a Python virtual environment:
`pip install -r requirements.txt`
Then run:
`python main.py`

Connect the controller before starting BIGOS. If Linux does not expose it to your user, check desktop game-controller permissions; do not run the whole application as root.

## Important limitations
- Plain .iso files are ambiguous if neither their folder nor filename identifies the console. Put them in a clearly named folder such as PS2, PSP, GameCube or Wii, or add the containing folder in Settings.
- ROM cover art, Heroic/Lutris integration, controller remapping/vibration, and automatic updates are not implemented yet.
- BIGOS uses original console-inspired styling, not copied Sony, Microsoft or Nintendo interface assets or startup music.
- The GitHub workflow checks Python syntax and packages the preview. It does not replace testing on Linux Mint with your actual controller and game files.
