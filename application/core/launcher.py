import shutil, subprocess, webbrowser

class GameLauncher:
    @staticmethod
    def launch(game):
        source=game.get("source","")
        uri=game.get("launch_command","")
        if source=="Steam" and uri.startswith("steam://"):
            steam=shutil.which("steam")
            if steam: subprocess.Popen([steam,uri],start_new_session=True)
            else: webbrowser.open(uri)
            return True
        if source=="Nieprzypisane":
            raise RuntimeError(
                "BIGOS znalazł ten obraz gry, ale nie wie, do jakiej konsoli należy. "
                "Umieść go w folderze PS2, PSP, Wii, GameCube albo Xbox i zeskanuj ponownie."
            )
        command=game.get("emulator_command")
        rom=game.get("install_path")
        if not command:
            raise RuntimeError("Nie znaleziono emulatora "+(source or "dla tej gry")+". Zainstaluj go i uruchom skanowanie ponownie.")
        if not rom:
            raise RuntimeError("Brak ścieżki do pliku gry.")
        if source=="Xemu":
            subprocess.Popen([*command,"-dvd_path",rom],start_new_session=True)
        else:
            subprocess.Popen([*command,rom],start_new_session=True)
        return True
