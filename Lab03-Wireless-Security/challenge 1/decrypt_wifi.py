"""Decrypt the selected station's traffic after the passphrase is recovered."""

import crack_wifi


if __name__ == "__main__":
    for station in ("f018981c8892", "8c85909ce00c"):
        crack_wifi.STATION = bytes.fromhex(station)
        anonce, snonce, _, _ = crack_wifi.read_handshake(crack_wifi.CAPTURE)
        print(f"\n=== Decrypting station {crack_wifi.STATION.hex(':')} ===")
        crack_wifi.decrypt_capture(crack_wifi.CAPTURE, anonce, snonce, "Acme676196")
