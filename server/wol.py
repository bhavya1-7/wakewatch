"""wol.py - Build and send Wake-on-LAN magic packets."""

import socket


def mac_to_bytes(mac: str) -> bytes:
    """Convert 'AA:BB:CC:DD:EE:FF' (or with '-') into 6 raw bytes."""
    cleaned = mac.replace(":", "").replace("-", "").strip()
    if len(cleaned) != 12:
        raise ValueError(f"Invalid MAC address: {mac!r}")
    try:
        return bytes.fromhex(cleaned)
    except ValueError:
        raise ValueError(f"Invalid MAC address: {mac!r}") from None


def build_magic_packet(mac: str) -> bytes:
    """6 bytes of 0xFF followed by the MAC repeated 16 times (102 bytes)."""
    return b"\xff" * 6 + mac_to_bytes(mac) * 16


def send_magic_packet(mac: str, broadcast_ip: str = "255.255.255.255",
                      port: int = 9, repeat: int = 3) -> None:
    """Send the magic packet as a UDP broadcast (repeated for reliability)."""
    packet = build_magic_packet(mac)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(repeat):
            sock.sendto(packet, (broadcast_ip, port))


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python wol.py AA:BB:CC:DD:EE:FF [broadcast_ip]")
        sys.exit(1)
    bcast = sys.argv[2] if len(sys.argv) > 2 else "255.255.255.255"
    send_magic_packet(sys.argv[1], bcast)
    print(f"Magic packet sent to {sys.argv[1]} via {bcast}")
