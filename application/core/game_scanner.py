import re, shutil, subprocess
from pathlib import Path

class GameScanner:
    EMULATORS = {
        "PCSX2": {"commands":["pcsx2","pcsx2-qt"],"flatpak":"net.pcsx2.PCSX2",
                  "ext":{".iso",".chd",".cso",".bin",".cue",".img",".gz"},
                  "folders":{"ps2","playstation 2","pcsx2","psx2"}},
        "PPSSPP": {"commands":["ppsspp","PPSSPPSDL"],"flatpak":"org.ppsspp.PPSSPP",
                   "ext":{".iso",".cso",".pbp",".chd"},
                   "folders":{"psp","playstation portable","ppsspp"}},
        "Dolphin": {"commands":["dolphin-emu","dolphin"],"flatpak":"org.DolphinEmu.dolphin-emu",
                    "ext":{".iso",".gcm",".gcz",".rvz",".wbfs",".wia"},
                    "folders":{"wii","gamecube","gc","dolphin","nintendo wii","nintendo gamecube"}},
    }
    DEFAULT_ROOTS=("Pulpit/roms","Pulpit/ROMs","Desktop/roms","Desktop/ROMs",
                   "roms","ROMs","Games/ROMs","Gry/ROMs","Pobrane/roms")

    def __init__(self, extra_roots=None):
        self.games=[]
        self.extra_roots=list(extra_roots or [])

    @staticmethod
    def _steam_roots():
        h=Path.home()
        candidates=[h/".steam/steam",h/".local/share/Steam",
                    h/".var/app/com.valvesoftware.Steam/data/Steam"]
        # Read Steam's library list so secondary disks are included.
        for base in list(candidates):
            vdf=base/"steamapps/libraryfolders.vdf"
            try:
                raw=vdf.read_text(encoding="utf-8",errors="replace")
                for value in re.findall(r'"path"\s+"([^"]+)"',raw):
                    candidates.append(Path(value).expanduser())
            except OSError:
                pass
        for parent in (Path("/media")/str(__import__("getpass").getuser()),Path("/mnt")):
            try:
                for vdf in parent.glob("*/steamapps/libraryfolders.vdf"):
                    raw=vdf.read_text(encoding="utf-8",errors="replace")
                    candidates.extend(Path(x).expanduser() for x in re.findall(r'"path"\s+"([^"]+)"',raw))
                    candidates.append(vdf.parent.parent)
            except OSError:
                pass
        unique={}
        for p in candidates:
            if p.exists(): unique[str(p.resolve())]=p
        return list(unique.values())

    @staticmethod
    def _acf(path):
        try:s=path.read_text(encoding="utf-8",errors="replace")
        except OSError:return None
        def v(k):
            m=re.search(rf'"{re.escape(k)}"\s+"([^"]*)"',s,re.I)
            return m.group(1).strip() if m else None
        app,name,folder=v("appid"),v("name"),v("installdir")
        return (app,name,folder) if app and name else None

    @staticmethod
    def _emu_cmd(config):
        for name in config["commands"]:
            path=shutil.which(name)
            if path:return [path]
        if shutil.which("flatpak"):
            try:
                if subprocess.run(["flatpak","info",config["flatpak"]],stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL,timeout=5).returncode==0:
                    return ["flatpak","run",config["flatpak"]]
            except (OSError,subprocess.TimeoutExpired):pass
        return None

    @staticmethod
    def _system_folder(path,root):
        try:parts=path.parent.relative_to(root).parts
        except ValueError:parts=path.parent.parts
        return {p.casefold() for p in (*parts,root.name)}

    def _classify_rom(self,path,config,root):
        suffix=path.suffix.casefold()
        tags=self._system_folder(path,root)
        if tags & config["folders"]:return True
        name=path.stem.casefold().replace("_"," ").replace("-"," ")
        if config is self.EMULATORS["PCSX2"]:
            return bool(re.search(r"gran.?turismo\s*[34]|\bgt\s*[34]\b|scus\s*97|scus\s*974",name)) or any(
                x in name for x in ("shadow of the colossus","god of war","metal gear solid 2","metal gear solid 3",
                                    "final fantasy x","tekken 5","ratchet and clank"))
        if config is self.EMULATORS["PPSSPP"]:
            return bool(re.search(r"\b(psp|ppsspp)\b",name)) or any(x in name for x in ("patapon","lumines","daxter","locoroco"))
        if config is self.EMULATORS["Dolphin"]:
            return suffix in {".gcm",".gcz",".rvz",".wbfs",".wia"} or any(
                x in name for x in ("gamecube","wii","super smash bros melee","mario kart double dash"))
        return False

    def scan(self):
        found={}
        for root in self._steam_roots():
            apps=root/"steamapps"
            if not apps.is_dir():continue
            for manifest in apps.glob("appmanifest_*.acf"):
                data=self._acf(manifest)
                if not data:continue
                app,name,folder=data
                dest=apps/"common"/folder if folder else None
                if dest and not dest.exists():continue
                found["steam:"+app]={"id":app,"name":name,"source":"Steam",
                    "launch_command":"steam://rungameid/"+app,"install_path":str(dest) if dest else "",
                    "emulator_command":None,"available":True}

        h=Path.home()
        roots=[h/p for p in self.DEFAULT_ROOTS]
        roots.extend(Path(p).expanduser() for p in self.extra_roots)
        unique={str(p.resolve()):p for p in roots if p.is_dir()}
        emulator_commands={name:self._emu_cmd(config) for name,config in self.EMULATORS.items()}
        for root in unique.values():
            try:
                for path in root.rglob("*"):
                    if not path.is_file() or path.is_symlink():continue
                    suffix=path.suffix.casefold()
                    for emulator,config in self.EMULATORS.items():
                        if suffix not in config["ext"] or not self._classify_rom(path,config,root):continue
                        resolved=str(path.resolve())
                        key=emulator+":"+resolved
                        if key in found:continue
                        command=emulator_commands[emulator]
                        found[key]={"id":resolved,"name":path.stem,"source":emulator,
                            "launch_command":None,"install_path":resolved,
                            "emulator_command":command,"available":bool(command)}
            except (OSError,PermissionError):continue
        self.games=sorted(found.values(),key=lambda g:(g["source"].casefold(),g["name"].casefold()))
        return self.games
