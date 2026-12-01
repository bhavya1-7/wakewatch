import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

import pytest
from wol import build_magic_packet, mac_to_bytes


def test_packet_length_and_header():
    packet = build_magic_packet("AA:BB:CC:DD:EE:FF")
    assert len(packet) == 102
    assert packet[:6] == b"\xff" * 6


def test_mac_repeated_16_times():
    mac = "AA:BB:CC:DD:EE:FF"
    packet = build_magic_packet(mac)
    assert packet[6:] == mac_to_bytes(mac) * 16


def test_accepts_dash_and_lowercase():
    assert mac_to_bytes("aa-bb-cc-dd-ee-ff") == mac_to_bytes("AA:BB:CC:DD:EE:FF")


def test_invalid_mac_rejected():
    with pytest.raises(ValueError):
        build_magic_packet("not-a-mac")
