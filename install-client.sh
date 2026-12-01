#!/usr/bin/env bash
# WakeWatch client installer - run once on each lab PC (Debian/Ubuntu).
#   sudo bash install-client.sh --server http://SERVER_IP:5000 [--token TOKEN] [--name NAME] [--iface IFACE]
set -euo pipefail

SERVER=""; TOKEN=""; NAME="$(hostname)"; IFACE=""

usage() {
  echo "Usage: sudo bash install-client.sh --server http://SERVER_IP:5000 [--token TOKEN] [--name NAME] [--iface IFACE]"
  exit 1
}

while [ $# -gt 0 ]; do
  case "$1" in
    --server) SERVER="${2:-}"; shift 2 ;;
    --token)  TOKEN="${2:-}";  shift 2 ;;
    --name)   NAME="${2:-}";   shift 2 ;;
    --iface)  IFACE="${2:-}";  shift 2 ;;
    *) usage ;;
  esac
done

[ -n "$SERVER" ] || usage
[ "$(id -u)" -eq 0 ] || { echo "Please run as root (use sudo)."; exit 1; }
SERVER="${SERVER%/}"
case "$SERVER" in http://*|https://*) ;; *) echo "--server must start with http:// or https://"; exit 1 ;; esac
if ! [[ "$NAME" =~ ^[A-Za-z0-9._-]{1,40}$ ]]; then
  echo "Invalid name '$NAME'. Use letters, digits, dot, dash, underscore (use --name)."; exit 1
fi

echo "[1/5] Installing dependencies"
if command -v apt-get >/dev/null 2>&1; then
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3 python3-psutil ethtool curl
else
  echo "  apt-get not found - make sure python3, psutil, ethtool and curl are installed."
fi

echo "[2/5] Installing client to /opt/wakewatch-client"
install -d /opt/wakewatch-client
SRC="$(dirname "${BASH_SOURCE[0]:-}")/client/node_client.py"
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$SRC" ]; then
  cp "$SRC" /opt/wakewatch-client/node_client.py
else
  curl -fsSL "$SERVER/client/node_client.py" -o /opt/wakewatch-client/node_client.py
fi

echo "[3/5] Enabling Wake-on-LAN (permanent)"
HOST="${SERVER#*://}"; HOST="${HOST%%/*}"; HOST="${HOST%%:*}"
if [ -z "$IFACE" ]; then
  IFACE="$(ip -4 route get "$HOST" 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="dev"){print $(i+1); exit}}' || true)"
fi
if [ -n "$IFACE" ] && command -v ethtool >/dev/null 2>&1; then
  [ -d "/sys/class/net/$IFACE/wireless" ] && echo "  WARNING: $IFACE is WiFi. Wake-on-LAN usually needs a wired connection."
  ETHTOOL="$(command -v ethtool)"
  "$ETHTOOL" -s "$IFACE" wol g 2>/dev/null || echo "  WARNING: could not set WoL on $IFACE (check BIOS settings)."
  cat > /etc/systemd/system/wakewatch-wol.service <<UNIT
[Unit]
Description=Enable Wake-on-LAN on $IFACE
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$ETHTOOL -s $IFACE wol g
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
UNIT
  systemctl enable wakewatch-wol.service >/dev/null 2>&1 || true
else
  echo "  Could not detect network interface - skipped (use --iface)."
fi

echo "[4/5] Creating service"
install -d -m 755 /etc/wakewatch
( umask 077; echo "WAKEWATCH_TOKEN=$TOKEN" > /etc/wakewatch/client.env )
PY="$(command -v python3)"
cat > /etc/systemd/system/wakewatch-client.service <<UNIT
[Unit]
Description=WakeWatch node client
After=network-online.target
Wants=network-online.target

[Service]
EnvironmentFile=-/etc/wakewatch/client.env
ExecStart=$PY /opt/wakewatch-client/node_client.py --server $SERVER --name $NAME
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

echo "[5/5] Starting"
systemctl daemon-reload
systemctl enable --now wakewatch-client.service

echo
echo "Done. This PC will appear on the dashboard as '$NAME'."
echo "  Check:  systemctl status wakewatch-client"
echo "  Logs:   journalctl -u wakewatch-client -f"
echo "  Also enable 'Wake on LAN' in this PC's BIOS if you have not already."
