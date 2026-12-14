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
                "BIGOS znalazł ten obraz gry, ale nie wie, czy to PS2, PSP czy Wii/GameCube. "
                "Przenieś go do folderu o nazwie PS2, PSP, Wii lub GameCube i zeskanuj ponownie."
            )
        command=game.get("emulator_command")
        rom=game.get("install_path")
        if not command:
            raise RuntimeError("Nie znaleziono emulatora "+(source or "dla tej gry")+". Zainstaluj go i uruchom skanowanie ponownie.")
        if command and rom:
            subprocess.Popen([*command,rom],start_new_session=True)
            return True
        raise RuntimeError("Nie można uruchomić gry: "+(source or "nieznane źródło"))
