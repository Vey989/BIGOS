"""Safe, opt-in updater for BIGOS Python source files."""
import json
import os
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from PySide6.QtCore import QThread, Signal

REPO_API = "https://api.github.com/repos/Vey989/BIGOS/commits/main"
ARCHIVE_URL = "https://api.github.com/repos/Vey989/BIGOS/zipball/main"
APP_DIR = Path(__file__).resolve().parents[1]


class UpdateWorker(QThread):
    completed = Signal(str, bool)
    failed = Signal(str)

    def __init__(self, installed_sha=""):
        super().__init__()
        self.installed_sha = installed_sha

    @staticmethod
    def _request(url):
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "BIGOS-Updater/0.7", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            return response.read()

    def run(self):
        try:
            info = json.loads(self._request(REPO_API).decode("utf-8"))
            latest_sha = info.get("sha", "")
            if not latest_sha:
                raise RuntimeError("GitHub nie zwrócił identyfikatora wersji.")
            if self.installed_sha and latest_sha == self.installed_sha:
                self.completed.emit(latest_sha, False)
                return

            archive = self._request(ARCHIVE_URL)
            replacements = {}
            with zipfile.ZipFile(__import__("io").BytesIO(archive)) as bundle:
                for name in bundle.namelist():
                    parts = Path(name).parts
                    if "application" not in parts:
                        continue
                    index = parts.index("application")
                    relative = Path(*parts[index + 1:])
                    if not relative.parts:
                        continue
                    allowed = relative.name == "main.py" or (
                        len(relative.parts) == 2 and relative.parts[0] == "core"
                        and relative.suffix == ".py"
                    )
                    if allowed and not any(part in ("..", ".") for part in relative.parts):
                        replacements[relative] = bundle.read(name)

            if Path("main.py") not in replacements or Path("core/game_scanner.py") not in replacements:
                raise RuntimeError("Pobrane archiwum nie zawiera kompletnego kodu BIGOS.")

            # Write each source file atomically. User settings, ROMs and .venv are untouched.
            for relative, content in replacements.items():
                target = APP_DIR / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                fd, temp_name = tempfile.mkstemp(prefix=".bigos-update-", dir=str(target.parent))
                try:
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(content)
                    os.replace(temp_name, target)
                finally:
                    if os.path.exists(temp_name):
                        os.unlink(temp_name)

            self.completed.emit(latest_sha, True)
        except Exception as exc:
            self.failed.emit(str(exc))
