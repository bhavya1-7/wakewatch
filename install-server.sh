#!/usr/bin/env bash
# WakeWatch server installer - run once on the server machine (Debian/Ubuntu).
#   sudo bash install-server.sh
# Optional: sudo ADMIN_PASSWORD=mypassword PORT=5000 bash install-server.sh
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "Please run as root (use sudo)."; exit 1; }
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-5000}"
APP=/opt/wakewatch
ENVFILE=/etc/wakewatch/server.env

echo "[1/5] Installing dependencies"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3 python3-venv python3-pip

echo "[2/5] Copying WakeWatch to $APP"
install -d "$APP"
cp -r "$SCRIPT_DIR/server" "$SCRIPT_DIR/client" "$SCRIPT_DIR/install-client.sh" "$APP/"
rm -rf "$APP/server/venv" "$APP/server/__pycache__" "$APP/server/devices.json"

echo "[3/5] Creating Python environment"
python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install -q -r "$APP/server/requirements.txt"

echo "[4/5] Writing configuration"
install -d -m 755 /etc/wakewatch /var/lib/wakewatch
if [ ! -f "$ENVFILE" ]; then
  ADMIN_PASSWORD="${ADMIN_PASSWORD:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(9))')}"
  CLIENT_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
  ( umask 077; cat > "$ENVFILE" <<ENV
DATA_DIR=/var/lib/wakewatch
PORT=$PORT
ADMIN_PASSWORD=$ADMIN_PASSWORD
CLIENT_TOKEN=$CLIENT_TOKEN
# BROADCAST_IP=192.168.1.255
ENV
  )
else
  echo "  Keeping existing $ENVFILE"
fi

cat > /etc/systemd/system/wakewatch-server.service <<UNIT
[Unit]
Description=WakeWatch server
After=network-online.target
Wants=network-online.target

[Service]
WorkingDirectory=$APP/server
EnvironmentFile=$ENVFILE
ExecStart=$APP/venv/bin/gunicorn --workers 1 --threads 8 --bind 0.0.0.0:\${PORT} app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

echo "[5/5] Starting"
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q "Status: active"; then
  ufw allow "${PORT}/tcp" >/dev/null
fi
systemctl daemon-reload
systemctl enable --now wakewatch-server.service

IP="$(hostname -I | awk '{print $1}')"
echo
echo "WakeWatch is running:  http://$IP:$PORT"
echo "  Login:     admin / $(grep '^ADMIN_PASSWORD=' "$ENVFILE" | cut -d= -f2-)"
echo "  Add a PC:  open the dashboard and click '+ Add PC' (it shows a one-line command)."
echo "  Logs:      journalctl -u wakewatch-server -f"
