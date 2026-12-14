import re, shutil, subprocess
from pathlib import Path

class GameScanner:
    EMULATORS = {
        "PCSX2": {
            "commands": ["pcsx2", "pcsx2-qt"], "flatpak": "net.pcsx2.PCSX2",
            "ext": {".iso", ".chd", ".cso", ".bin", ".cue", ".img", ".gz"},
            "folders": {"ps2", "playstation 2", "pcsx2", "psx2"},
        },
        "PPSSPP": {
            "commands": ["ppsspp", "PPSSPPSDL"], "flatpak": "org.ppsspp.PPSSPP",
            "ext": {".iso", ".cso", ".pbp", ".chd"},
            "folders": {"psp", "playstation portable", "ppsspp"},
        },
        "Dolphin": {
            "commands": ["dolphin-emu", "dolphin"], "flatpak": "org.DolphinEmu.dolphin-emu",
            "ext": {".iso", ".gcm", ".gcz", ".rvz", ".wbfs", ".wia"},
            "folders": {"wii", "gamecube", "gc", "dolphin", "nintendo wii", "nintendo gamecube"},
        },
    }
    ROOTS = ("roms", "ROMs", "Games/ROMs", "Gry/ROMs", "Pulpit/roms", "Pulpit/ROMs")

    def __init__(self):
        self.games = []

    @staticmethod
    def _steam_roots():
        h = Path.home()
        return [p for p in (h/".steam/steam", h/".local/share/Steam",
                            h/".var/app/com.valvesoftware.Steam/data/Steam") if p.exists()]

    @staticmethod
    def _acf(path):
        try:
            s = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        def v(k):
            m = re.search(rf'"{re.escape(k)}"\\s+"([^"]*)"', s, re.I)
            return m.group(1).strip() if m else None
        app, name, folder = v("appid"), v("name"), v("installdir")
        return (app, name, folder) if app and name else None

    @staticmethod
    def _emu_cmd(config):
        for name in config["commands"]:
            path = shutil.which(name)
            if path:
                return [path]
        if shutil.which("flatpak"):
            try:
                if subprocess.run(["flatpak", "info", config["flatpak"]],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  timeout=5).returncode == 0:
                    return ["flatpak", "run", config["flatpak"]]
            except (OSError, subprocess.TimeoutExpired):
                pass
        return None

    @staticmethod
    def _folder_tags(path):
        return {part.casefold() for part in path.parts}

    def _classify_rom(self, path, config):
        suffix = path.suffix.casefold()
        tags = self._folder_tags(path)
        # Explicit system folders always win; don't infer a console from .iso alone.
        if tags & config["folders"]:
            return True
        name = path.stem.casefold()
        if config is self.EMULATORS["PCSX2"]:
            if re.search(r"gran.?turismo.?[34]|\bgt[34]\b|scus[_ -]?97|scus[_ -]?97", name):
                return True
            if any(x in name for x in ("ps2", "playstation 2", "pcsx2")):
                return True
            # Generic ISO/CHD files in a generic ROM folder default to PS2 only
            # when the filename itself identifies a PlayStation 2 title.
            return False
        if config is self.EMULATORS["Dolphin"]:
            if any(x in name for x in ("gamecube", "wii", "dolphin", "rvz", "wbfs")):
                return True
            # .gcm/.gcz/.rvz/.wbfs/.wia are Nintendo-specific. A plain .iso
            # is ambiguous and must not be assigned to Dolphin by extension alone.
            return suffix in {".gcm", ".gcz", ".rvz", ".wbfs", ".wia"}
        if config is self.EMULATORS["PPSSPP"]:
            return any(x in name for x in ("psp", "ppsspp", "playstation portable"))
        return False

    def scan(self):
        found = {}
        for root in self._steam_roots():
            apps = root / "steamapps"
            if not apps.is_dir():
                continue
            for manifest in apps.glob("appmanifest_*.acf"):
                data = self._acf(manifest)
                if not data:
                    continue
                app, name, folder = data
                dest = apps / "common" / folder if folder else None
                if dest and not dest.exists():
                    continue
                found["steam:" + app] = {
                    "id": app, "name": name, "source": "Steam",
                    "launch_command": "steam://rungameid/" + app,
                    "install_path": str(dest) if dest else "", "emulator_command": None,
                }

        home = Path.home()
        roots = [home / p for p in self.ROOTS]
        for emulator, config in self.EMULATORS.items():
            command = self._emu_cmd(config)
            if not command:
                continue
            seen = set()
            for root in roots:
                if not root.is_dir():
                    continue
                try:
                    for path in root.rglob("*"):
                        if not path.is_file() or path.suffix.casefold() not in config["ext"]:
                            continue
                        resolved = str(path.resolve())
                        if resolved in seen or not self._classify_rom(path, config):
                            continue
                        seen.add(resolved)
                        found[emulator + ":" + resolved] = {
                            "id": resolved, "name": path.stem, "source": emulator,
                            "launch_command": None, "install_path": resolved,
                            "emulator_command": command,
                        }
                except OSError:
                    continue
        self.games = sorted(found.values(), key=lambda g: (g["source"].casefold(), g["name"].casefold()))
        return self.games
