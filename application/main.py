
import sys
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QStackedWidget, QFrame,
    QGridLayout, QMessageBox
)

APP_NAME = "BIGOS"
CONFIG_DIR = Path.home() / ".config" / "bigos"
CONFIG_FILE = CONFIG_DIR / "settings.json"

THEMES = {
    "Cyberpunk": {
        "background": "#101316",
        "panel": "#191f24",
        "accent": "#b6ff3b",
        "text": "#f2f5f0",
        "muted": "#9ba6a0"
    },
    "PlayStation": {
        "background": "#10182b",
        "panel": "#1b2944",
        "accent": "#4b9cff",
        "text": "#f4f7ff",
        "muted": "#aab9d4"
    },
    "Xbox": {
        "background": "#101810",
        "panel": "#1b291b",
        "accent": "#72df55",
        "text": "#f3fff0",
        "muted": "#a9c5a2"
    },
    "Switch": {
        "background": "#f0f2f5",
        "panel": "#ffffff",
        "accent": "#e83c50",
        "text": "#20232a",
        "muted": "#666d78"
    }
}


def load_settings():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"theme": "Cyberpunk"}


def save_settings(settings):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(settings, indent=4),
        encoding="utf-8"
    )


class BigosWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.settings = load_settings()
        self.current_theme = self.settings.get("theme", "Cyberpunk")

        if self.current_theme not in THEMES:
            self.current_theme = "Cyberpunk"

        self.setWindowTitle("BIGOS — Gaming made simple")
        self.setMinimumSize(1000, 650)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.pages = {}
        self.create_home()
        self.create_library()
        self.create_settings()

        self.apply_theme()
        self.show_page("home")

        QShortcut(QKeySequence("Escape"), self, activated=self.show_home)
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_fullscreen)

    def create_page(self, name):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(45, 35, 45, 35)
        layout.setSpacing(20)
        self.pages[name] = page
        self.stack.addWidget(page)
        return page, layout

    def create_home(self):
        page, layout = self.create_page("home")

        title = QLabel("🍲 BIGOS")
        title.setObjectName("mainTitle")
        layout.addWidget(title)

        subtitle = QLabel("GAMING MADE SIMPLE.")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        layout.addSpacing(35)

        welcome = QLabel("Witaj w swoim centrum gier.")
        welcome.setObjectName("heading")
        layout.addWidget(welcome)

        description = QLabel(
            "Jedno miejsce dla Twoich gier, emulatorów i ulubionych launcherów."
        )
        description.setObjectName("muted")
        layout.addWidget(description)

        layout.addSpacing(25)

        buttons = QGridLayout()
        buttons.setSpacing(15)

        items = [
            ("🎮  Biblioteka gier", lambda: self.show_page("library")),
            ("🎨  Wybierz motyw", lambda: self.show_page("settings")),
            ("⚙️  Ustawienia", lambda: self.show_page("settings")),
        ]

        for index, (text, action) in enumerate(items):
            button = QPushButton(text)
            button.setMinimumHeight(85)
            button.clicked.connect(action)
            buttons.addWidget(button, index // 2, index % 2)

        layout.addLayout(buttons)
        layout.addStretch()

        footer = QLabel("BIGOS 0.2 • WERSJA ROZWOJOWA")
        footer.setObjectName("muted")
        layout.addWidget(footer)

    def create_library(self):
        page, layout = self.create_page("library")

        title = QLabel("BIBLIOTEKA GIER")
        title.setObjectName("heading")
        layout.addWidget(title)

        message = QLabel(
            "Twoja biblioteka jest jeszcze pusta.\n\n"
            "W kolejnych etapach dodamy wykrywanie gier ze Steam,\n"
            "Heroic, Lutris oraz emulatorów."
        )
        message.setObjectName("muted")
        layout.addWidget(message)

        layout.addStretch()

        back = QPushButton("←  Powrót do menu")
        back.clicked.connect(self.show_home)
        layout.addWidget(back)

    def create_settings(self):
        page, layout = self.create_page("settings")

        title = QLabel("USTAWIENIA WYGLĄDU")
        title.setObjectName("heading")
        layout.addWidget(title)

        description = QLabel("Wybierz wygląd swojego BIGOS-a:")
        description.setObjectName("muted")
        layout.addWidget(description)

        layout.addSpacing(15)

        for theme_name in THEMES:
            button = QPushButton(f"🎨  {theme_name}")
            button.setMinimumHeight(65)
            button.clicked.connect(
                lambda checked=False, name=theme_name: self.change_theme(name)
            )
            layout.addWidget(button)

        layout.addStretch()

        back = QPushButton("←  Powrót do menu")
        back.clicked.connect(self.show_home)
        layout.addWidget(back)

    def change_theme(self, theme_name):
        self.current_theme = theme_name
        self.settings["theme"] = theme_name
        save_settings(self.settings)
        self.apply_theme()

    def apply_theme(self):
        theme = THEMES[self.current_theme]

        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {theme['background']};
                color: {theme['text']};
                font-family: "DejaVu Sans";
                font-size: 15px;
            }}

            QLabel#mainTitle {{
                font-size: 48px;
                font-weight: bold;
                color: {theme['accent']};
            }}

            QLabel#heading {{
                font-size: 30px;
                font-weight: bold;
            }}

            QLabel#subtitle {{
                color: {theme['accent']};
                font-size: 14px;
                font-weight: bold;
                letter-spacing: 3px;
            }}

            QLabel#muted {{
                color: {theme['muted']};
                font-size: 15px;
            }}

            QPushButton {{
                background-color: {theme['panel']};
                color: {theme['text']};
                border: 2px solid {theme['accent']};
                border-radius: 12px;
                padding: 16px;
                text-align: left;
                font-size: 17px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {theme['accent']};
                color: {theme['background']};
            }}

            QPushButton:focus {{
                border: 3px solid {theme['accent']};
            }}
        """)

    def show_page(self, name):
        self.stack.setCurrentWidget(self.pages[name])

    def show_home(self):
        self.show_page("home")

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    window = BigosWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
