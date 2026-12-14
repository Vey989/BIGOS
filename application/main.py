import json
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget
)

from core.controller import ControllerManager
from core.game_scanner import GameScanner
from core.launcher import GameLauncher

APP_NAME = "BIGOS"
CONFIG_DIR = Path.home() / ".config" / "bigos"
CONFIG_FILE = CONFIG_DIR / "settings.json"

THEMES = {
    "Cyberpunk": {"bg": "#0d1117", "panel": "#171f27", "accent": "#b6ff3b", "text": "#f2f6f0", "muted": "#9ba9a1"},
    "PlayStation": {"bg": "#10182b", "panel": "#1b2944", "accent": "#4b9cff", "text": "#f4f7ff", "muted": "#aab9d4"},
    "Xbox": {"bg": "#101810", "panel": "#1b291b", "accent": "#72df55", "text": "#f3fff0", "muted": "#a9c5a2"},
    "Switch": {"bg": "#f0f2f5", "panel": "#ffffff", "accent": "#e83c50", "text": "#20232a", "muted": "#666d78"},
}


def load_settings():
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_settings(settings):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")


class BigosWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.current_theme = self.settings.get("theme", "Cyberpunk")
        if self.current_theme not in THEMES:
            self.current_theme = "Cyberpunk"

        self.scanner = GameScanner()
        self.controller_manager = ControllerManager()
        self.games = []

        self.setWindowTitle("BIGOS — Gaming made simple")
        self.setMinimumSize(900, 600)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(26, 22, 26, 22)
        outer.setSpacing(16)

        header = QHBoxLayout()
        brand = QLabel("🍲 BIGOS")
        brand.setObjectName("brand")
        header.addWidget(brand)
        header.addStretch()
        self.theme_choice = QComboBox()
        self.theme_choice.addItems(THEMES.keys())
        self.theme_choice.setCurrentText(self.current_theme)
        self.theme_choice.currentTextChanged.connect(self.change_theme)
        self.theme_choice.setAccessibleName("Motyw BIGOS")
        header.addWidget(QLabel("Motyw"))
        header.addWidget(self.theme_choice)
        outer.addLayout(header)

        self.pages = QStackedWidget()
        outer.addWidget(self.pages, 1)
        self.home_page = self.build_home()
        self.library_page = self.build_library()
        self.settings_page = self.build_settings()
        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.library_page)
        self.pages.addWidget(self.settings_page)

        footer = QLabel("BIGOS 0.2 • WERSJA ROZWOJOWA")
        footer.setObjectName("muted")
        outer.addWidget(footer)

        QShortcut(QKeySequence("Escape"), self, activated=self.show_home)
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_fullscreen)
        self.apply_theme()
        self.refresh_controllers()

    def make_button(self, text, callback):
        button = QPushButton(text)
        button.setMinimumHeight(54)
        button.clicked.connect(callback)
        return button

    def build_home(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 25, 10, 10)
        title = QLabel("Twoje centrum gier.")
        title.setObjectName("hero")
        layout.addWidget(title)
        intro = QLabel("Jedno miejsce dla gier zainstalowanych na Twoim komputerze.")
        intro.setObjectName("muted")
        layout.addWidget(intro)
        layout.addSpacing(20)

        row = QHBoxLayout()
        row.addWidget(self.make_button("🎮  Biblioteka gier", self.show_library))
        row.addWidget(self.make_button("⚙️  Ustawienia", self.show_settings))
        layout.addLayout(row)

        self.controller_summary = QLabel("Kontrolery: sprawdzanie…")
        self.controller_summary.setObjectName("muted")
        layout.addSpacing(12)
        layout.addWidget(self.controller_summary)
        layout.addWidget(self.make_button("Wykryj kontrolery ponownie", self.refresh_controllers))
        layout.addStretch()
        return page

    def build_library(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        heading = QLabel("BIBLIOTEKA GIER")
        heading.setObjectName("heading")
        layout.addWidget(heading)

        actions = QHBoxLayout()
        actions.addWidget(self.make_button("Skanuj Steam", self.scan_games))
        actions.addWidget(self.make_button("← Menu", self.show_home))
        layout.addLayout(actions)

        self.game_list = QListWidget()
        self.game_list.itemDoubleClicked.connect(self.launch_selected_game)
        layout.addWidget(self.game_list, 1)

        self.game_status = QLabel("Wybierz „Skanuj Steam”, aby wyszukać zainstalowane gry.")
        self.game_status.setObjectName("muted")
        layout.addWidget(self.game_status)
        layout.addWidget(self.make_button("Uruchom zaznaczoną grę", self.launch_selected_game))
        return page

    def build_settings(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        heading = QLabel("USTAWIENIA")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        note = QLabel(
            "Wybierz motyw z listy u góry. BIGOS zapamiętuje wybór.\n"
            "F11 — pełny ekran • Escape — powrót do menu.\n\n"
            "Własne tapety, muzyka menu, mapowanie przycisków i wibracje "
            "są zaplanowane, ale nie są jeszcze dostępne."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()
        layout.addWidget(self.make_button("← Menu", self.show_home))
        return page

    def change_theme(self, name):
        if name not in THEMES:
            return
        self.current_theme = name
        self.settings["theme"] = name
        save_settings(self.settings)
        self.apply_theme()

    def apply_theme(self):
        t = THEMES[self.current_theme]
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{ background: {t['bg']}; color: {t['text']}; font-family: 'DejaVu Sans'; font-size: 15px; }}
            QLabel#brand {{ color: {t['accent']}; font-size: 34px; font-weight: 900; }}
            QLabel#hero {{ color: {t['accent']}; font-size: 34px; font-weight: 800; }}
            QLabel#heading {{ font-size: 27px; font-weight: 800; }}
            QLabel#muted {{ color: {t['muted']}; }}
            QPushButton {{ background: {t['panel']}; color: {t['text']}; border: 2px solid {t['accent']}; border-radius: 12px; padding: 12px 16px; font-weight: 700; text-align: left; }}
            QPushButton:hover, QPushButton:focus {{ background: {t['accent']}; color: {t['bg']}; }}
            QComboBox, QListWidget {{ background: {t['panel']}; color: {t['text']}; border: 1px solid {t['accent']}; border-radius: 8px; padding: 8px; }}
            QListWidget::item {{ padding: 10px; }}
            QListWidget::item:selected {{ background: {t['accent']}; color: {t['bg']}; }}
        """)

    def scan_games(self):
        self.game_list.clear()
        self.games = self.scanner.scan()
        for game in self.games:
            item = QListWidgetItem(f"{game['name']}   •   {game['source']}")
            item.setData(Qt.ItemDataRole.UserRole, game)
            self.game_list.addItem(item)
        if self.games:
            self.game_status.setText(f"Znaleziono {len(self.games)} zainstalowanych gier Steam.")
        else:
            self.game_status.setText("Nie znaleziono gier Steam. Sprawdź, czy Steam jest zainstalowany i gry są pobrane.")

    def launch_selected_game(self, *_):
        item = self.game_list.currentItem()
        if item is None:
            QMessageBox.information(self, "BIGOS", "Najpierw zaznacz grę na liście.")
            return
        game = item.data(Qt.ItemDataRole.UserRole)
        try:
            GameLauncher.launch(game)
        except (RuntimeError, OSError) as error:
            QMessageBox.warning(self, "Nie można uruchomić gry", str(error))

    def refresh_controllers(self):
        devices = self.controller_manager.scan()
        if devices:
            names = sorted({device.name for device in devices})
            self.controller_summary.setText("Wykryte kontrolery: " + ", ".join(names))
        else:
            self.controller_summary.setText("Nie wykryto kontrolerów. Podłącz pad i spróbuj ponownie.")

    def show_home(self):
        self.pages.setCurrentWidget(self.home_page)

    def show_library(self):
        self.pages.setCurrentWidget(self.library_page)

    def show_settings(self):
        self.pages.setCurrentWidget(self.settings_page)

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = BigosWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
