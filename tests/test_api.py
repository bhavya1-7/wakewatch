import base64
import os
import sys
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["ADMIN_PASSWORD"] = "secret"
os.environ["CLIENT_TOKEN"] = "tok"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

import pytest
import app as wakewatch

ADMIN = {"Authorization": "Basic " + base64.b64encode(b"admin:secret").decode()}
TOKEN = {"X-Token": "tok"}
MAC = "A4:5E:60:1B:2C:3D"


@pytest.fixture()
def client():
    wakewatch.save_devices([])
    wakewatch.state.clear()
    return wakewatch.app.test_client()


def beat(c, name="pc-1", mac=MAC, headers=TOKEN, **extra):
    return c.post("/api/heartbeat", json={"name": name, "mac": mac, "cpu": 5, "ram": 20, **extra}, headers=headers)


def test_dashboard_requires_login(client):
    assert client.get("/api/devices").status_code == 401
    assert client.get("/api/devices", headers=ADMIN).status_code == 200


def test_heartbeat_requires_token(client):
    assert beat(client, headers={}).status_code == 401
    assert beat(client, headers={"X-Token": "wrong"}).status_code == 401


def test_auto_register_and_online(client):
    assert beat(client, broadcast="192.168.1.255").status_code == 200
    devices = client.get("/api/devices", headers=ADMIN).get_json()
    assert devices[0]["name"] == "pc-1" and devices[0]["online"] is True
    assert devices[0]["mac"] == MAC and devices[0]["broadcast"] == "192.168.1.255"


def test_unknown_without_mac_rejected(client):
    assert beat(client, mac=None).status_code == 400


def test_invalid_name_rejected(client):
    assert beat(client, name="<script>").status_code == 400


def test_offline_after_timeout(client, monkeypatch):
    beat(client)
    real = wakewatch.time.time
    monkeypatch.setattr(wakewatch.time, "time", lambda: real() + 60)
    assert client.get("/api/devices", headers=ADMIN).get_json()[0]["online"] is False


def test_manual_add_duplicate_and_delete(client):
    body = {"name": "pc-2", "mac": "aa-bb-cc-dd-ee-ff"}
    assert client.post("/api/devices", json=body, headers=ADMIN).status_code == 201
    assert client.post("/api/devices", json=body, headers=ADMIN).status_code == 409
    assert client.post("/api/devices", json={"name": "x", "mac": "bad"}, headers=ADMIN).status_code == 400
    assert client.delete("/api/devices/pc-2", headers=ADMIN).status_code == 200
    assert client.delete("/api/devices/pc-2", headers=ADMIN).status_code == 404


def test_wake_uses_device_broadcast(client, monkeypatch):
    sent = []
    monkeypatch.setattr(wakewatch, "send_magic_packet", lambda mac, ip: sent.append((mac, ip)))
    beat(client, broadcast="10.0.5.255")
    assert client.post("/api/wake/pc-1", headers=ADMIN).status_code == 200
    assert sent == [(MAC, "10.0.5.255")]
    assert client.post("/api/wake/nope", headers=ADMIN).status_code == 404


def test_install_command_contains_token(client):
    cmd = client.get("/api/install-command", headers=ADMIN).get_json()["command"]
    assert "install-client.sh" in cmd and "--token tok" in cmd


def test_install_files_served_without_login(client):
    assert client.get("/install-client.sh").status_code == 200
    assert client.get("/client/node_client.py").status_code == 200
