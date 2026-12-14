import re, shutil, subprocess
from pathlib import Path
class GameScanner:
 EMULATORS={
 "PCSX2":{"commands":["pcsx2","pcsx2-qt"],"flatpak":"net.pcsx2.PCSX2","ext":{".iso",".chd",".cso",".bin",".cue",".img",".gz"},"folders":["ps2","PS2","PlayStation 2","PCSX2"]},
 "PPSSPP":{"commands":["ppsspp","PPSSPPSDL"],"flatpak":"org.ppsspp.PPSSPP","ext":{".iso",".cso",".pbp",".chd"},"folders":["psp","PSP","PlayStation Portable","PPSSPP"]},
 "Dolphin":{"commands":["dolphin-emu","dolphin"],"flatpak":"org.DolphinEmu.dolphin-emu","ext":{".iso",".gcm",".gcz",".rvz",".wbfs",".wia"},"folders":["wii","Wii","gamecube","GameCube","Dolphin"]}}
 def __init__(self):self.games=[]
 @staticmethod
 def _steam_roots():
  h=Path.home(); return [p for p in [h/".steam/steam",h/".local/share/Steam",h/".var/app/com.valvesoftware.Steam/data/Steam"] if p.exists()]
 @staticmethod
 def _acf(path):
  try:s=path.read_text(encoding="utf-8",errors="replace")
  except OSError:return None
  def v(k):
   m=re.search(rf'"{re.escape(k)}"\s+"([^"]*)"',s,re.I); return m.group(1).strip() if m else None
  a,n,d=v("appid"),v("name"),v("installdir"); return (a,n,d) if a and n else None
 def _emu_cmd(self,c):
  for name in c["commands"]:
   path=shutil.which(name)
   if path:return [path]
  if shutil.which("flatpak"):
   try:
    if subprocess.run(["flatpak","info",c["flatpak"]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5).returncode==0:return ["flatpak","run",c["flatpak"]]
   except (OSError,subprocess.TimeoutExpired):pass
  return None
 def scan(self):
  found={}
  for root in self._steam_roots():
   apps=root/"steamapps"
   if not apps.is_dir():continue
   for f in apps.glob("appmanifest_*.acf"):
    data=self._acf(f)
    if not data:continue
    app,name,folder=data; dest=apps/"common"/folder if folder else None
    if dest and not dest.exists():continue
    found["steam:"+app]={"id":app,"name":name,"source":"Steam","launch_command":"steam://rungameid/"+app,"install_path":str(dest) if dest else "","emulator_command":None}
  home=Path.home()
  for emu,c in self.EMULATORS.items():
   cmd=self._emu_cmd(c)
   if not cmd:continue
   roots=[home/"roms",home/"ROMs",home/"Games"/"ROMs",home/"Gry"/"ROMs",home/"Pulpit"/"roms"]
   for folder in c["folders"]:roots += [home/"roms"/folder,home/"ROMs"/folder]
   seen=set()
   for root in dict.fromkeys(roots):
    if not root.is_dir():continue
    try:
     for f in root.rglob("*"):
      if not f.is_file() or f.suffix.lower() not in c["ext"]:continue
      path=str(f.resolve())
      if path in seen:continue
      seen.add(path); found[emu+":"+path]={"id":path,"name":f.stem,"source":emu,"launch_command":None,"install_path":path,"emulator_command":cmd}
    except OSError:pass
  self.games=sorted(found.values(),key=lambda x:(x["source"].casefold(),x["name"].casefold())); return self.games
