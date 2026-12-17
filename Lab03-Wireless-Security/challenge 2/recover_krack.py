#!/usr/bin/env python3
"""Recover the client login request by exploiting repeated CCMP nonces."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
CAPTURE = HERE / "capture-7.pcap"
KNOWN_PLAINTEXT = HERE / "expense-form.txt"
DONOR_FRAME = "190"
TARGET_FRAME = "385"
TARGET_STATION = "f0:18:98:b3:ea:c5"
REUSED_PN = "0x00000000000c"
HEADER_LENGTH = 48  # LLC/SNAP (8) + IPv4 (20) + TCP (20)
MIC_LENGTH = 8


def find_tshark() -> str:
    located = shutil.which("tshark")
    if located:
        return located
    windows_path = Path(r"C:\Program Files\Wireshark\tshark.exe")
    if windows_path.exists():
        return str(windows_path)
    raise FileNotFoundError("tshark was not found. Install Wireshark or add tshark to PATH.")


def extract_packets(tshark: str) -> dict[str, tuple[str, str, bytes]]:
    display_filter = f"frame.number == {DONOR_FRAME} || frame.number == {TARGET_FRAME}"
    command = [
        tshark,
        "-r",
        str(CAPTURE),
        "-Y",
        display_filter,
        "-T",
        "fields",
        "-E",
        "separator=\t",
        "-e",
        "frame.number",
        "-e",
        "wlan.ta",
        "-e",
        "wlan.ccmp.extiv",
        "-e",
        "data.data",
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    packets: dict[str, tuple[str, str, bytes]] = {}
    for line in result.stdout.splitlines():
        number, transmitter, pn, body_hex = line.split("\t", 3)
        packets[number] = (transmitter.lower(), pn.lower(), bytes.fromhex(body_hex))
    return packets


def xor_bytes(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right))


def main() -> int:
    if not CAPTURE.is_file() or not KNOWN_PLAINTEXT.is_file():
        print("Place capture-7.pcap and expense-form.txt beside this script.", file=sys.stderr)
        return 2

    packets = extract_packets(find_tshark())
    donor = packets[DONOR_FRAME]
    target = packets[TARGET_FRAME]
    if donor[:2] != target[:2]:
        raise ValueError("The selected frames do not share transmitter and CCMP packet number.")
    if donor[0] != TARGET_STATION or donor[1] != REUSED_PN:
        raise ValueError("The selected packets are not the observed target station/PN reuse.")

    known = KNOWN_PLAINTEXT.read_bytes()
    donor_body = donor[2]
    target_body = target[2]
    expected_donor_length = HEADER_LENGTH + len(known) + MIC_LENGTH
    if len(donor_body) != expected_donor_length:
        raise ValueError(
            f"Known file does not match the donor TCP payload: expected {expected_donor_length} "
            f"encrypted bytes, found {len(donor_body)}."
        )

    donor_ciphertext = donor_body[HEADER_LENGTH : HEADER_LENGTH + len(known)]
    keystream = xor_bytes(donor_ciphertext, known)
    target_payload_length = len(target_body) - HEADER_LENGTH - MIC_LENGTH
    if target_payload_length <= 0 or target_payload_length > len(keystream):
        raise ValueError("The reused keystream does not cover the target TCP payload.")

    target_ciphertext = target_body[HEADER_LENGTH : HEADER_LENGTH + target_payload_length]
    plaintext = xor_bytes(target_ciphertext, keystream[:target_payload_length])
    print(plaintext.decode("utf-8", errors="replace"))
    match = re.search(rb"netsec\{[^}]+\}", plaintext, re.IGNORECASE)
    if match:
        print(f"\nRecovered flag: {match.group().decode('ascii')}")
        return 0
    print("\nNo netsec{...} value found in recovered payload.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
