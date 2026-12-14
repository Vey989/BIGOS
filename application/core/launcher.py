import shutil, subprocess, webbrowser
class GameLauncher:
 @staticmethod
 def launch(game):
  source=game.get("source",""); uri=game.get("launch_command","")
  if source=="Steam" and uri.startswith("steam://"):
   steam=shutil.which("steam")
   subprocess.Popen([steam,uri],start_new_session=True) if steam else webbrowser.open(uri)
   return True
  cmd=game.get("emulator_command"); rom=game.get("install_path")
  if cmd and rom:subprocess.Popen([*cmd,rom],start_new_session=True); return True
  raise RuntimeError("Nieobsługiwane źródło gry: "+(source or "nieznane"))
