#!/usr/bin/env bash
set -e

detect() {
  if [ -n "$TERMUX_VERSION" ] || [ -d /data/data/com.termux ]; then echo termux
  elif command -v apt >/dev/null 2>&1; then echo debian
  else echo unknown; fi
}

PLATFORM="$(detect)"
echo "[*] platform: $PLATFORM"

if [ "$PLATFORM" = "termux" ]; then
  pkg update -y
  pkg install -y python git openssl openssh clang rust libxml2 libxslt unzip curl
  PIP="pip"
elif [ "$PLATFORM" = "debian" ]; then
  sudo apt update
  sudo apt install -y python3 python3-pip python3-venv openssl openssh-client curl unzip
  PIP="pip3"
else
  echo "[!] unsupported platform, continuing with generic pip"; PIP="pip3"
fi

cd "$(dirname "$0")"

$PIP install --upgrade pip || true
$PIP install -r requirements.txt || $PIP install --break-system-packages -r requirements.txt

mkdir -p snapshots logs bin
chmod +x run.sh

[ -f config.json ] || python3 - <<'PY'
import json, secrets, os
cfg = {
  "host": "0.0.0.0",
  "port": 8080,
  "bind_mode": "lan",
  "bind_custom": "127.0.0.1",
  "admin_user": "admin",
  "admin_pass": secrets.token_urlsafe(9),
  "secret_key": secrets.token_hex(32),
  "public_url": "",
  "redirect_mode": "real",
  "custom_redirect": "https://example.com",
  "active_window": 60,
  "auto_refresh_hours": 24,
  "tunnel": "none",
  "tunnel_autostart": False,
  "ngrok_authtoken": ""
}
json.dump(cfg, open("config.json","w"), indent=2)
os.chmod("config.json", 0o600)
print("[+] config.json created")
PY

echo "[*] pre-fetching tunnel binaries (cloudflared, ngrok)"
python3 - <<'PY'
from core import tunnel
for k in ("cloudflared", "ngrok"):
    try:
        print("    ", k, "->", tunnel.ensure_binary(k))
    except Exception as e:
        print("    ", k, "failed:", e)
PY

python3 phishgui.py --init

echo
echo "=============================================="
echo " admin user : $(python3 -c "import json;print(json.load(open('config.json'))['admin_user'])")"
echo " admin pass : $(python3 -c "import json;print(json.load(open('config.json'))['admin_pass'])")"
echo " panel      : http://127.0.0.1:8080/admin"
echo "=============================================="
echo " start: ./run.sh   [--localhost | --lan | --host IP | --port N | --tunnel KIND]"