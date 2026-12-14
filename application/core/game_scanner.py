import re, shutil, subprocess
from pathlib import Path

class GameScanner:
    EMULATORS = {
        "PCSX2": {"commands":["pcsx2-qt","pcsx2"],"flatpak":"net.pcsx2.PCSX2",
                  "ext":{".iso",".chd",".cso",".bin",".cue",".img",".gz"},
                  "folders":{"ps2","playstation 2","playstation2","pcsx2","psx2"}},
        "PPSSPP": {"commands":["ppsspp","PPSSPPSDL"],"flatpak":"org.ppsspp.PPSSPP",
                   "ext":{".iso",".cso",".pbp",".chd"},
                   "folders":{"psp","playstation portable","playstationportable","ppsspp"}},
        "Dolphin": {"commands":["dolphin-emu","dolphin"],"flatpak":"org.DolphinEmu.dolphin-emu",
                    "ext":{".iso",".gcm",".gcz",".rvz",".wbfs",".wia"},
                    "folders":{"wii","gamecube","game cube","gc","dolphin","nintendo wii","nintendo gamecube"}},
        "Xemu": {"commands":["xemu"],"flatpak":"app.xemu.xemu",
                 "ext":{".iso",".xiso",".cci"},
                 "folders":{"xbox","xbox classic","original xbox","xemu"}},
    }
    DEFAULT_ROOTS=("Pulpit/roms","Pulpit/ROMs","Desktop/roms","Desktop/ROMs",
                   "roms","ROMs","Games/ROMs","Gry/ROMs","Pobrane/roms","Pobrane/ROMs")

    def __init__(self, extra_roots=None):
        self.games=[]
        self.extra_roots=list(extra_roots or [])

    @staticmethod
    def _steam_roots():
        h=Path.home()
        candidates=[h/".steam/steam",h/".steam/root",h/".local/share/Steam",
                    h/".var/app/com.valvesoftware.Steam/data/Steam"]
        for base in list(candidates):
            vdf=base/"steamapps/libraryfolders.vdf"
            try:
                raw=vdf.read_text(encoding="utf-8",errors="replace")
                candidates.extend(Path(x).expanduser() for x in re.findall(r'"path"\s+"([^"]+)"',raw))
            except OSError:
                pass
        for parent in (Path("/media")/Path.home().name,Path("/mnt")):
            try:
                for vdf in parent.glob("*/steamapps/libraryfolders.vdf"):
                    raw=vdf.read_text(encoding="utf-8",errors="replace")
                    candidates.extend(Path(x).expanduser() for x in re.findall(r'"path"\s+"([^"]+)"',raw))
                    candidates.append(vdf.parent.parent)
            except OSError:
                pass
        unique={}
        for p in candidates:
            try:
                if p.exists(): unique[str(p.resolve())]=p
            except OSError: pass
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
    def _folder_tags(path,root):
        try: parts=path.parent.relative_to(root).parts
        except ValueError: parts=path.parent.parts
        return {p.casefold().replace("_"," ").replace("-"," ").strip() for p in (*parts,root.name)}

    def _classify_rom(self,path,config,root):
        suffix=path.suffix.casefold()
        tags=self._folder_tags(path,root)
        if tags & config["folders"] or any(tag.startswith(folder+" ") for tag in tags for folder in config["folders"] if len(folder)>2): return True
        name=(path.stem+" "+path.parent.name).casefold().replace("_"," ").replace("-"," ")
        if config is self.EMULATORS["PCSX2"]:
            serial=bool(re.search(r'\b(scus|slus|sles|slps|scps|sles|pcsx2)[ _-]?\d{3,6}\b',name))
            known=bool(re.search(r'gran.?turismo\s*[34]|\bgt\s*[34]\b',name))
            known=known or any(x in name for x in ("shadow of the colossus","god of war","metal gear solid 2",
                "metal gear solid 3","final fantasy x","tekken 5","ratchet and clank","jak and daxter"))
            return serial or known
        if config is self.EMULATORS["PPSSPP"]:
            return bool(re.search(r'\b(psp|ppsspp|u[a-z]{3}[ _-]?\d{4,6}|npj[a-z]{2}[ _-]?\d{4,6})\b',name)) or any(
                x in name for x in ("patapon","lumines","daxter","locoroco","god of war chains"))
        if config is self.EMULATORS["Dolphin"]:
            return suffix in {".gcm",".gcz",".rvz",".wbfs",".wia"} or any(
                x in name for x in ("gamecube","wii","super smash bros melee","mario kart double dash"))
        if config is self.EMULATORS["Xemu"]:
            return suffix in {".xiso",".cci"} or any(
                x in name for x in ("xbox","xemu","halo combat evolved","fable","conker"))
        return False

    def scan(self):
        found={}
        for root in self._steam_roots():
            apps=root/"steamapps"
            if not apps.is_dir(): continue
            try: manifests=apps.glob("appmanifest_*.acf")
            except OSError: continue
            for manifest in manifests:
                data=self._acf(manifest)
                if not data: continue
                app,name,folder=data
                dest=apps/"common"/folder if folder else None
                if dest and not dest.exists(): continue
                found["steam:"+app]={"id":app,"name":name,"source":"Steam",
                    "launch_command":"steam://rungameid/"+app,"install_path":str(dest) if dest else "",
                    "emulator_command":None,"available":True}

        h=Path.home()
        roots=[h/p for p in self.DEFAULT_ROOTS]
        roots.extend(Path(p).expanduser() for p in self.extra_roots)
        unique={}
        for p in roots:
            try:
                if p.is_dir(): unique[str(p.resolve())]=p
            except OSError: pass
        commands={name:self._emu_cmd(config) for name,config in self.EMULATORS.items()}
        for root in unique.values():
            try:
                for path in root.rglob("*"):
                    try:
                        if path.is_symlink() or not path.is_file() or any(
                            part.startswith(".") for part in path.relative_to(root).parts): continue
                        suffix=path.suffix.casefold()
                        classified=False
                        for emulator,config in self.EMULATORS.items():
                            if suffix not in config["ext"] or not self._classify_rom(path,config,root): continue
                            resolved=str(path.resolve())
                            key=emulator+":"+resolved
                            if key not in found:
                                command=commands[emulator]
                                found[key]={"id":resolved,"name":path.stem,"source":emulator,
                                    "launch_command":None,"install_path":resolved,
                                    "emulator_command":command,"available":bool(command)}
                            classified=True
                        # Do not silently hide ambiguous disc images. Show them separately
                        # instead of guessing the console and launching with the wrong emulator.
                        if not classified and suffix in {".iso",".chd",".cso"}:
                            resolved=str(path.resolve())
                            key="unassigned:"+resolved
                            found.setdefault(key,{"id":resolved,"name":path.stem,"source":"Nieprzypisane",
                                "launch_command":None,"install_path":resolved,
                                "emulator_command":None,"available":False})
                    except (OSError,PermissionError): continue
            except (OSError,PermissionError): continue
        self.games=sorted(found.values(),key=lambda g:(g["source"].casefold(),g["name"].casefold()))
        return self.games
