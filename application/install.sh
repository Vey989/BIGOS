#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENV="$APP_DIR/.venv"
PYTHON="${PYTHON:-python3}"

if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Brak Python 3. Zainstaluj go poleceniem: sudo apt install python3 python3-venv"
  exit 1
fi

if ! "$PYTHON" -c 'import venv' >/dev/null 2>&1; then
  echo "Instaluję obsługę środowisk Python..."
  sudo apt-get update
  sudo apt-get install -y python3-venv python3-pip
fi

if command -v apt-get >/dev/null 2>&1; then
  echo "Sprawdzam biblioteki systemowe Qt..."
  sudo apt-get install -y libxcb-cursor0 libxkbcommon-x11-0 libegl1 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-xinerama0 libxcb-xkb1
fi

echo "Tworzę środowisko BIGOS..."
"$PYTHON" -m venv "$VENV"
"$VENV/bin/python" -m pip install --upgrade pip
"$VENV/bin/python" -m pip install -r "$APP_DIR/requirements.txt"

cat > "$APP_DIR/run-bigos.sh" <<RUNNER
#!/usr/bin/env bash
set -Eeuo pipefail
cd "$APP_DIR"
exec "$VENV/bin/python" "$APP_DIR/main.py" "\$@"
RUNNER
chmod +x "$APP_DIR/run-bigos.sh"

mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/bigos.desktop" <<DESKTOP
[Desktop Entry]
Version=1.0
Type=Application
Name=BIGOS
Comment=Twoje centrum gier
Exec=$APP_DIR/run-bigos.sh
Path=$APP_DIR
Terminal=false
Categories=Game;
StartupNotify=true
DESKTOP
chmod +x "$HOME/.local/share/applications/bigos.desktop"

echo
echo "Gotowe! BIGOS został zainstalowany."
echo "Uruchom go z menu aplikacji lub plikiem: $APP_DIR/run-bigos.sh"
