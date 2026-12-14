# 🍲 BIGOS 0.2

**Gaming made simple.** A console-style game hub for Linux Mint 22.3.

## Current prototype features

- Four selectable interface themes: Cyberpunk, PlayStation-inspired, Xbox-inspired and Switch-inspired.
- Theme choice saved in `~/.config/bigos/settings.json`.
- Fullscreen toggle with F11 and home navigation with Escape.
- Steam library scan based on installed Steam app manifests.
- Launch of detected Steam games through their Steam URI.
- Basic Linux input-device discovery for game controllers.

## Not implemented yet

Heroic and Lutris discovery/launch, emulator integration, controller button input and remapping, vibration controls, per-game confirm-button settings, custom wallpapers, menu music, installer and automatic updates are future work. The theme names describe visual inspiration; this project is not affiliated with Sony, Microsoft or Nintendo.

## Requirements

- Linux Mint 22.3 (or another compatible Linux desktop)
- Python 3.10+
- PySide6

## Run from the application directory

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

If the virtual environment cannot be created because venv is missing, install the distribution's Python venv package first.

## Notes

Steam detection looks for local `appmanifest_*.acf` files in common native and Flatpak Steam locations. Only installed entries with a valid install directory are listed. The current controller module detects device names; it does not yet read button events or control vibration.

BIGOS is a free community project under active development.
