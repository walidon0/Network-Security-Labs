"""Offline WPA2-PSK mask search for the supplied challenge capture."""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path
import struct
from concurrent.futures import ProcessPoolExecutor, as_completed

CAPTURE = str(Path(__file__).with_name("capture-7.pcap"))
SSID = b"Acme-WiFi"
AP = bytes.fromhex("001a1ec17650")
STATION = bytes.fromhex("8c85909ce00c")
START = 0
STOP = 1_000_000
CHUNK = 20_000

_ANONCE = b""
_SNONCE = b""
_EAPOL = b""
_MIC = b""


def read_handshake(path: str) -> tuple[bytes, bytes, bytes, bytes]:
    with open(path, "rb") as capture:
        header = capture.read(24)
        if len(header) != 24:
            raise ValueError("Not a complete classic PCAP file")
        magic = header[:4]
        endian = "<" if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        linktype = struct.unpack_from(endian + "I", header, 20)[0]
        if linktype != 127:
            raise ValueError(f"Expected radiotap PCAP link type 127, got {linktype}")

        frames = []
        while record := capture.read(16):
            if len(record) != 16:
                break
            _, _, length, _ = struct.unpack(endian + "IIII", record)
            frames.append(capture.read(length))

    m1 = m2 = None
    for frame in frames:
        if len(frame) < 40:
            continue
        rt_len = struct.unpack_from("<H", frame, 2)[0]
        fc = struct.unpack_from("<H", frame, rt_len)[0]
        if (fc >> 2) & 3 != 2:
            continue
        hdr_len = 24 + (6 if fc & 0x8000 else 0)
        offset = rt_len + hdr_len
        if frame[offset:offset + 8] != bytes.fromhex("aaaa03000000888e"):
            continue
        eapol = frame[offset + 8:]
        if len(eapol) < 99 or eapol[1] != 3:
            continue
        addr1, addr2 = frame[rt_len + 4:rt_len + 10], frame[rt_len + 10:rt_len + 16]
        key_info = int.from_bytes(eapol[5:7], "big")
        if addr2 == AP and addr1 == STATION and key_info == 0x008a:
            m1 = eapol
        elif addr2 == STATION and addr1 == AP and key_info == 0x010a:
            m2 = eapol

    if not m1 or not m2:
        raise ValueError("Could not find the selected AP/station message 1 and 2")

    eapol_mic_zeroed = bytearray(m2)
    mic = bytes(eapol_mic_zeroed[81:97])
    eapol_mic_zeroed[81:97] = b"\0" * 16
    return m1[17:49], m2[17:49], bytes(eapol_mic_zeroed), mic


def decrypt_capture(path: str, anonce: bytes, snonce: bytes, password: str) -> None:
    from cryptography.hazmat.primitives.ciphers.aead import AESCCM

    pmk = hashlib.pbkdf2_hmac("sha1", password.encode(), SSID, 4096, 32)
    addresses = min(AP, STATION) + max(AP, STATION)
    nonces = min(anonce, snonce) + max(anonce, snonce)
    seed = b"Pairwise key expansion\0" + addresses + nonces
    ptk = b"".join(hmac.new(pmk, seed + bytes([i]), hashlib.sha1).digest() for i in range(4))
    temporal_key = ptk[32:48]
    aesccm = AESCCM(temporal_key, tag_length=8)

    with open(path, "rb") as capture:
        header = capture.read(24)
        endian = "<" if header[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        frame_number = 0
        failures = 0
        while record := capture.read(16):
            if len(record) != 16:
                break
            sec, usec, length, _ = struct.unpack(endian + "IIII", record)
            frame = capture.read(length)
            frame_number += 1
            rt_len = struct.unpack_from("<H", frame, 2)[0]
            fc = struct.unpack_from("<H", frame, rt_len)[0]
            if (fc >> 2) & 3 != 2 or not (fc & 0x4000):
                continue
            a1 = frame[rt_len + 4:rt_len + 10]
            a2 = frame[rt_len + 10:rt_len + 16]
            a3 = frame[rt_len + 16:rt_len + 22]
            if AP not in (a1, a2, a3) or STATION not in (a1, a2, a3):
                continue
            to_ds, from_ds = bool(fc & 0x0100), bool(fc & 0x0200)
            header_len = 24 + (6 if to_ds and from_ds else 0)
            qos = ((fc >> 4) & 8) != 0
            qos_ctrl = b"\0\0"
            if qos:
                qos_ctrl = frame[rt_len + header_len:rt_len + header_len + 2]
                header_len += 2
            ccmp = frame[rt_len + header_len:]
            if len(ccmp) < 16:
                continue
            pn = bytes((ccmp[7], ccmp[6], ccmp[5], ccmp[4], ccmp[1], ccmp[0]))
            nonce = bytes((qos_ctrl[0] & 0x0f,)) + a2 + pn
            seq_ctrl = struct.unpack_from("<H", frame, rt_len + 22)[0]
            aad_fc = (fc & 0xc78f) | 0x4000
            if qos:
                aad_fc &= ~0x8000
            aad = struct.pack("<H", aad_fc) + a1 + a2 + a3
            aad += struct.pack("<H", seq_ctrl & 0x000f)
            if to_ds and from_ds:
                aad += frame[rt_len + 24:rt_len + 30]
            if qos:
                aad += struct.pack("<H", struct.unpack("<H", qos_ctrl)[0] & 0x008f)
            try:
                plaintext = aesccm.decrypt(nonce, ccmp[8:], aad)
            except Exception:
                failures += 1
                continue
            print(f"\nFrame {frame_number} at {sec}.{usec:06d}:", plaintext.hex())
            if plaintext.startswith(bytes.fromhex("aaaa03000000")):
                print("LLC payload:", plaintext[8:].decode("utf-8", "replace"))
        print(f"\nCCMP decrypt failures for selected station: {failures}")


def init_worker(anonce: bytes, snonce: bytes, eapol: bytes, mic: bytes) -> None:
    global _ANONCE, _SNONCE, _EAPOL, _MIC
    _ANONCE, _SNONCE, _EAPOL, _MIC = anonce, snonce, eapol, mic


def check_range(bounds: tuple[int, int]) -> str | None:
    start, stop = bounds
    addresses = min(AP, STATION) + max(AP, STATION)
    nonces = min(_ANONCE, _SNONCE) + max(_ANONCE, _SNONCE)
    label = b"Pairwise key expansion\0"
    for number in range(start, stop):
        password = f"Acme{number:06d}".encode("ascii")
        pmk = hashlib.pbkdf2_hmac("sha1", password, SSID, 4096, 32)
        seed = label + addresses + nonces
        ptk = b"".join(hmac.new(pmk, seed + bytes([i]), hashlib.sha1).digest() for i in range(4))
        candidate_mic = hmac.new(ptk[:16], _EAPOL, hashlib.sha1).digest()[:16]
        if hmac.compare_digest(candidate_mic, _MIC):
            return password.decode("ascii")
    return None


def main() -> None:
    anonce, snonce, eapol, mic = read_handshake(CAPTURE)
    ranges = [(n, min(n + CHUNK, STOP)) for n in range(START, STOP, CHUNK)]
    print(f"Searching {START:,}–{STOP - 1:,} using the Acme-WiFi handshake on {AP.hex(':')}...")
    with ProcessPoolExecutor(initializer=init_worker, initargs=(anonce, snonce, eapol, mic)) as pool:
        futures = [pool.submit(check_range, bounds) for bounds in ranges]
        for future in as_completed(futures):
            result = future.result()
            if result:
                for pending in futures:
                    pending.cancel()
                print("Passphrase:", result)
                decrypt_capture(CAPTURE, anonce, snonce, result)
                return
    print("No matching passphrase found in the stated pattern.")


if __name__ == "__main__":
    main()
