
import json
import os
from pathlib import Path


class GameScanner:
    def __init__(self):
        self.games = []

    def scan(self):
        self.games = []

        self._scan_steam()
        self._scan_desktop_games()

        return self.games

    def _add_game(self, name, source, launch_command):
        if not name:
            return

        if any(game["name"] == name for game in self.games):
            return

        self.games.append({
            "name": name,
            "source": source,
            "launch_command": launch_command
        })

    def _scan_steam(self):
        steam_paths = [
            Path.home() / ".local/share/Steam/steamapps",
            Path.home() / ".steam/steam/steamapps",
            Path.home() / ".var/app/com.valvesoftware.Steam/data/Steam/steamapps"
        ]

        for steam_path in steam_paths:
            if not steam_path.exists():
                continue

            for manifest in steam_path.glob("appmanifest_*.acf"):
                try:
                    text = manifest.read_text(
                        encoding="utf-8",
                        errors="ignore"
                    )

                    name = None
                    app_id = None

                    lines = text.splitlines()

                    for index, line in enumerate(lines):
                        if '"name"' in line:
                            name = line.split('"')[-2]

                        if '"appid"' in line:
                            app_id = line.split('"')[-2]

                    if name and app_id:
                        self._add_game(
                            name,
                            "Steam",
                            f"steam://rungameid/{app_id}"
                        )

                except OSError:
                    continue

    def _scan_desktop_games(self):
        desktop_dirs = [
            Path.home() / ".local/share/applications",
            Path("/usr/share/applications")
        ]

        for directory in desktop_dirs:
            if not directory.exists():
                continue

            for desktop_file in directory.glob("*.desktop"):
                try:
                    content = desktop_file.read_text(
                        encoding="utf-8",
                        errors="ignore"
                    )

                    name = None
                    command = None

                    for line in content.splitlines():
                        if line.startswith("Name=") and name is None:
                            name = line.split("=", 1)[1].strip()

                        if line.startswith("Exec=") and command is None:
                            command = line.split("=", 1)[1].strip()

                    if name and command:
                        self._add_game(
                            name,
                            "System",
                            command
                        )

                except OSError:
                    continue


if __name__ == "__main__":
    scanner = GameScanner()

    for game in scanner.scan():
        print(f'{game["name"]} [{game["source"]}]')
