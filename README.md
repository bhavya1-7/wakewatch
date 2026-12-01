# WakeWatch

Remote power and health monitoring for computer labs, built on Wake-on-LAN.
See every PC's status on one dashboard and wake any sleeping PC with one click.

## How it works
- **Client** (`client/node_client.py`) runs on each lab PC and sends a heartbeat (CPU, RAM, IP, MAC) to the server over HTTP/TCP every 5 seconds. The first heartbeat registers the PC automatically.
- **Server** (`server/app.py`) tracks heartbeats. No heartbeat for 15 seconds means offline.
- **Wake**: the server sends a Wake-on-LAN magic packet (6 x 0xFF + target MAC x 16) as a UDP broadcast.

## Install (Debian/Ubuntu)

### 1. Server (once, on one always-on machine)
```bash
git clone <your-repo-url> && cd wakewatch
sudo bash install-server.sh
```
It prints the dashboard URL and the admin password. Open the dashboard and log in as `admin`.

### 2. Each lab PC (once)
In the dashboard click **+ Add PC**, copy the one-line command, and run it on the lab PC:
```bash
curl -fsSL http://SERVER_IP:5000/install-client.sh | sudo bash -s -- --server http://SERVER_IP:5000 --token TOKEN
```
This installs the client, enables Wake-on-LAN permanently, and starts the client on every boot.
Use `--name lab-pc-01` to choose the dashboard name (default: hostname).

### 3. BIOS
Enable "Wake on LAN" in each PC's BIOS. Use wired Ethernet and test waking from sleep first.

## Dashboard (React)
The dashboard is a React app in `frontend/` with a macOS-style glass design, light/dark mode,
live CPU/RAM rings, search and filters, and "Wake all". The **built version is already committed**
in `server/static/`, so installing and running WakeWatch never needs Node.

Only if you want to change the UI:
```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 (proxies the API to the Flask server on port 5000)
npm run build    # writes the finished dashboard into ../server/static
```
Commit the rebuilt `server/static/` afterwards.

## Requirements
- Server and PCs on the same subnet (the wake packet is a broadcast).
- Wired Ethernet on the PCs you want to wake.
- Port 5000 reachable from the PCs to the server.

## Run without installing (development)
```bash
cd server && python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && python app.py      # open mode, no login
python3 client/node_client.py --server http://127.0.0.1:5000 --name test-pc
```

## Configuration (`/etc/wakewatch/server.env`)
| Variable | Meaning |
|---|---|
| `ADMIN_PASSWORD` | Dashboard password (user: `admin`) |
| `CLIENT_TOKEN` | Shared secret PCs must send |
| `BROADCAST_IP` | Force one broadcast address (otherwise each PC reports its own) |
| `AUTO_REGISTER` | `0` to stop PCs registering themselves |
| `OFFLINE_AFTER` | Seconds before a PC counts as offline (default 15) |

## Uninstall
Client: `sudo systemctl disable --now wakewatch-client wakewatch-wol && sudo rm -rf /opt/wakewatch-client /etc/systemd/system/wakewatch-*.service /etc/wakewatch`
Server: `sudo systemctl disable --now wakewatch-server && sudo rm -rf /opt/wakewatch /var/lib/wakewatch /etc/systemd/system/wakewatch-server.service`

## Tests
`pip install pytest && python -m pytest tests`

## Limitations / future work
HTTP only (use a reverse proxy for HTTPS), single subnet, remote shutdown, wake scheduling, React frontend.
