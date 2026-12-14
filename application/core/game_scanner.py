import re
from pathlib import Path


class GameScanner:
    """Wykrywa gry zainstalowane w bibliotekach Steam."""

    def __init__(self):
        self.games = []

    @staticmethod
    def _steam_roots():
        home = Path.home()
        candidates = [
            home / ".steam/steam",
            home / ".local/share/Steam",
            home / ".var/app/com.valvesoftware.Steam/data/Steam",
        ]
        roots = []
        for candidate in candidates:
            if candidate.exists() and candidate not in roots:
                roots.append(candidate)
        return roots

    @staticmethod
    def _read_acf(path):
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

        def value(key):
            match = re.search(
                rf'"{re.escape(key)}"\s+"([^"]*)"',
                content,
                flags=re.IGNORECASE,
            )
            return match.group(1).strip() if match else None

        app_id = value("appid")
        name = value("name")
        install_dir = value("installdir")
        if not app_id or not name:
            return None
        return app_id, name, install_dir

    def scan(self):
        found = {}
        for steam_root in self._steam_roots():
            steamapps = steam_root / "steamapps"
            if not steamapps.is_dir():
                continue

            for manifest in steamapps.glob("appmanifest_*.acf"):
                parsed = self._read_acf(manifest)
                if not parsed:
                    continue

                app_id, name, install_dir = parsed
                if install_dir:
                    install_path = steamapps / "common" / install_dir
                    if not install_path.exists():
                        continue
                else:
                    install_path = None

                found[app_id] = {
                    "id": app_id,
                    "name": name,
                    "source": "Steam",
                    "launch_command": f"steam://rungameid/{app_id}",
                    "install_path": str(install_path) if install_path else "",
                }

        self.games = sorted(found.values(), key=lambda game: game["name"].casefold())
        return self.games


if __name__ == "__main__":
    for game in GameScanner().scan():
        print(f'{game["name"]} [{game["source"]}]')
