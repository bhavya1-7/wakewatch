"""
node_client.py - WakeWatch client. Runs on every lab PC.

Every few seconds it sends a heartbeat (name, CPU %, RAM %, IP, MAC, broadcast
address) to the WakeWatch server over HTTP (TCP). The first heartbeat also
registers the PC on the server automatically, so nobody has to type MAC addresses.
"""

import argparse
import json
import os
import socket
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

import psutil


def get_local_ip(server_url: str) -> str:
    """Find which of our IPs is used to reach the server."""
    host = urlparse(server_url).hostname or "8.8.8.8"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect((host, 80))   # UDP connect sends no data
            return s.getsockname()[0]
    except OSError:
        return "unknown"


def get_network_info(server_url: str):
    """Return (ip, mac, broadcast) of the interface that reaches the server."""
    ip = get_local_ip(server_url)
    mac = broadcast = None
    for addrs in psutil.net_if_addrs().values():
        if any(a.family == socket.AF_INET and a.address == ip for a in addrs):
            for a in addrs:
                if a.family == socket.AF_INET:
                    broadcast = a.broadcast
                elif a.family == psutil.AF_LINK:
                    mac = a.address.replace("-", ":").lower()
    if mac and set(mac.replace(":", "")) == {"0"}:
        mac = None   # loopback has no real MAC
    return ip, mac, broadcast


def send_heartbeat(server_url: str, name: str, token: str) -> None:
    ip, mac, broadcast = get_network_info(server_url)
    payload = {
        "name": name,
        "cpu": psutil.cpu_percent(interval=1),
        "ram": psutil.virtual_memory().percent,
        "ip": ip,
        "mac": mac,
        "broadcast": broadcast,
    }
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Token"] = token
    req = urllib.request.Request(
        server_url.rstrip("/") + "/api/heartbeat",
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5):
        pass
    print(f"[ok] heartbeat sent  CPU {payload['cpu']}%  RAM {payload['ram']}%")


def main() -> None:
    parser = argparse.ArgumentParser(description="WakeWatch node client")
    parser.add_argument("--server", required=True, help="e.g. http://192.168.1.10:5000")
    parser.add_argument("--name", default=socket.gethostname(),
                        help="name shown on the dashboard (default: hostname)")
    parser.add_argument("--token", default=os.environ.get("WAKEWATCH_TOKEN", ""),
                        help="shared secret (or set WAKEWATCH_TOKEN)")
    parser.add_argument("--interval", type=int, default=5, help="seconds between heartbeats")
    args = parser.parse_args()

    print(f"WakeWatch client '{args.name}' -> {args.server} every {args.interval}s")
    while True:
        try:
            send_heartbeat(args.server, args.name, args.token)
        except urllib.error.HTTPError as e:
            print(f"[error] server rejected heartbeat: HTTP {e.code} {e.read().decode(errors='ignore')[:120]}")
        except (urllib.error.URLError, OSError) as e:
            print(f"[error] cannot reach server: {e}")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
