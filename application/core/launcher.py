import shutil
import subprocess
import webbrowser


class GameLauncher:
    """Uruchamia gry przez oficjalne URI launchera."""

    @staticmethod
    def launch(game):
        source = game.get("source", "")
        command = game.get("launch_command", "")

        if source == "Steam" and command.startswith("steam://"):
            steam = shutil.which("steam")
            if steam:
                subprocess.Popen([steam, command], start_new_session=True)
            else:
                webbrowser.open(command)
            return True

        raise RuntimeError(
            f"Nieobsługiwany sposób uruchamiania gry: {source or 'nieznany'}"
        )
