"""
app.py - WakeWatch central server.

- Lab PCs send heartbeats over HTTP/TCP (and register themselves automatically).
- The dashboard shows live status and sends Wake-on-LAN magic packets (UDP broadcast).
- Optional security: CLIENT_TOKEN (for PCs) and ADMIN_PASSWORD (for the dashboard).
"""

import hmac
import ipaddress
import json
import os
import re
import tempfile
import threading
import time
from functools import wraps

from flask import Flask, Response, jsonify, request, send_from_directory

from wol import mac_to_bytes, send_magic_packet

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
DATA_DIR = os.environ.get("DATA_DIR", BASE_DIR)
DEVICES_FILE = os.path.join(DATA_DIR, "devices.json")

OFFLINE_AFTER = int(os.environ.get("OFFLINE_AFTER", 15))      # seconds
BROADCAST_OVERRIDE = os.environ.get("BROADCAST_IP", "")       # force one broadcast address
PORT = int(os.environ.get("PORT", 5000))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")         # empty = no login (dev mode)
CLIENT_TOKEN = os.environ.get("CLIENT_TOKEN", "")             # empty = no token (dev mode)
AUTO_REGISTER = os.environ.get("AUTO_REGISTER", "1") == "1"
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,40}$")

app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"))

state_lock = threading.Lock()
file_lock = threading.Lock()
state = {}   # name -> {"last_seen", "cpu", "ram", "ip"}


# ---------- helpers ----------
def load_devices():
    try:
        with open(DEVICES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save_devices(devices):
    os.makedirs(DATA_DIR, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=DATA_DIR)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(devices, f, indent=2)
    os.replace(tmp, DEVICES_FILE)


def normalize_mac(mac):
    raw = mac_to_bytes(mac)
    if raw == b"\x00" * 6:
        raise ValueError("MAC address cannot be all zeros")
    return ":".join(f"{b:02X}" for b in raw)


def valid_broadcast(value):
    try:
        return str(ipaddress.IPv4Address(value)) if value else None
    except ValueError:
        return None


def same(a, b):
    return hmac.compare_digest(str(a).encode(), str(b).encode())


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if ADMIN_PASSWORD:
            auth = request.authorization
            if not auth or not same(auth.password or "", ADMIN_PASSWORD):
                return Response("Login required (username: admin)", 401,
                                {"WWW-Authenticate": 'Basic realm="WakeWatch"'})
        return f(*args, **kwargs)
    return wrapper


# ---------- pages and install files ----------
@app.route("/")
@admin_required
def dashboard():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/install-client.sh")
def install_script():
    return send_from_directory(ROOT_DIR, "install-client.sh", mimetype="text/plain")


@app.route("/client/node_client.py")
def client_file():
    return send_from_directory(os.path.join(ROOT_DIR, "client"), "node_client.py", mimetype="text/plain")


# ---------- API used by lab PCs ----------
@app.route("/api/heartbeat", methods=["POST"])
def heartbeat():
    if CLIENT_TOKEN and not same(request.headers.get("X-Token", ""), CLIENT_TOKEN):
        return jsonify({"error": "Invalid token"}), 401

    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        return jsonify({"error": "Invalid name (letters, digits, . _ - only)"}), 400

    mac = None
    if data.get("mac"):
        try:
            mac = normalize_mac(data["mac"])
        except ValueError:
            mac = None
    broadcast = valid_broadcast(data.get("broadcast"))

    with file_lock:
        devices = load_devices()
        device = next((d for d in devices if d["name"] == name), None)
        if device is None:
            if not AUTO_REGISTER:
                return jsonify({"error": f"Unknown device: {name!r}"}), 404
            if not mac:
                return jsonify({"error": "Unknown device and no valid MAC sent"}), 400
            device = {"name": name, "mac": mac}
            if broadcast:
                device["broadcast"] = broadcast
            devices.append(device)
            save_devices(devices)
        else:
            changed = False
            if mac and device["mac"] != mac:
                device["mac"], changed = mac, True
            if broadcast and device.get("broadcast") != broadcast:
                device["broadcast"], changed = broadcast, True
            if changed:
                save_devices(devices)

    with state_lock:
        state[name] = {
            "last_seen": time.time(),
            "cpu": data.get("cpu"),
            "ram": data.get("ram"),
            "ip": data.get("ip") or request.remote_addr,
        }
    return jsonify({"ok": True})


# ---------- API used by the dashboard ----------
@app.route("/api/devices")
@admin_required
def list_devices():
    now = time.time()
    result = []
    with state_lock:
        for d in load_devices():
            s = state.get(d["name"])
            online = bool(s) and (now - s["last_seen"]) <= OFFLINE_AFTER
            result.append({
                "name": d["name"],
                "mac": d["mac"],
                "broadcast": d.get("broadcast"),
                "online": online,
                "cpu": s["cpu"] if online else None,
                "ram": s["ram"] if online else None,
                "ip": s["ip"] if s else None,
                "last_seen_ago": round(now - s["last_seen"]) if s else None,
            })
    return jsonify(result)


@app.route("/api/devices", methods=["POST"])
@admin_required
def add_device():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "")
    if not isinstance(name, str) or not NAME_RE.match(name):
        return jsonify({"error": "Invalid name (letters, digits, . _ - only)"}), 400
    try:
        mac = normalize_mac(data.get("mac", ""))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    device = {"name": name, "mac": mac}
    broadcast = valid_broadcast(data.get("broadcast"))
    if broadcast:
        device["broadcast"] = broadcast
    with file_lock:
        devices = load_devices()
        if any(d["name"] == name for d in devices):
            return jsonify({"error": "A device with this name already exists"}), 409
        devices.append(device)
        save_devices(devices)
    return jsonify({"ok": True}), 201


@app.route("/api/devices/<name>", methods=["DELETE"])
@admin_required
def delete_device(name):
    with file_lock:
        devices = load_devices()
        remaining = [d for d in devices if d["name"] != name]
        if len(remaining) == len(devices):
            return jsonify({"error": "Unknown device"}), 404
        save_devices(remaining)
    with state_lock:
        state.pop(name, None)
    return jsonify({"ok": True})


@app.route("/api/wake/<name>", methods=["POST"])
@admin_required
def wake(name):
    device = next((d for d in load_devices() if d["name"] == name), None)
    if not device:
        return jsonify({"error": "Unknown device"}), 404
    target = BROADCAST_OVERRIDE or device.get("broadcast") or "255.255.255.255"
    try:
        send_magic_packet(device["mac"], target)
    except (ValueError, OSError) as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"ok": True, "message": f"Magic packet sent to {name} via {target}"})


@app.route("/api/install-command")
@admin_required
def install_command():
    host = request.host_url.rstrip("/")
    cmd = f"curl -fsSL {host}/install-client.sh | sudo bash -s -- --server {host}"
    if CLIENT_TOKEN:
        cmd += f" --token {CLIENT_TOKEN}"
    return jsonify({"command": cmd})


if __name__ == "__main__":
    mode = "secured" if ADMIN_PASSWORD else "OPEN (dev mode, no login)"
    print(f"WakeWatch server on http://0.0.0.0:{PORT}  [{mode}]")
    app.run(host="0.0.0.0", port=PORT)
