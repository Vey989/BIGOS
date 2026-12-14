# BIGOS 0.4 preview

BIGOS is a Linux game hub prototype for Linux Mint and other desktop Linux systems.

## Included in 0.4
- Steam library scan and launch.
- ROM scanning for PCSX2, PPSSPP and Dolphin.
- Safer console classification: a plain .iso is ambiguous; Dolphin no longer claims every ISO. Put games in named folders such as ~/roms/PS2, ~/roms/PSP, ~/roms/GameCube or ~/roms/Wii. Known Gran Turismo 3/4 filename patterns are assigned to PCSX2.
- Controller navigation through pygame-ce/SDL (D-pad or left stick, primary button to activate, Start to return home).
- Steam library cover art lookup from Steam's public image CDN.
- Original generated ambient menu sound; custom music remains selectable.
- Animated theme background effects.

## Install / update
Use a Python virtual environment and install all dependencies:
`pip install -r requirements.txt`
Then run:
`python main.py`

For controller access, connect the controller before starting BIGOS. If Linux does not expose it to your user, check your desktop's game-controller permissions; do not run the whole application as root.

## Known limitations
- ROM artwork lookup, Heroic/Lutris integration, controller remapping/vibration, and automatic updates are not included yet.
- A plain .iso cannot reliably identify its console without inspecting disc contents or its folder/name. Put ambiguous files in a system-named folder.
- This is an original console-inspired interface, not an exact reproduction and is not affiliated with Sony, Microsoft or Nintendo.
