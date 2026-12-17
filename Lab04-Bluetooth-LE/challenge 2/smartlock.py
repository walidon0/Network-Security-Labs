
import socket
import zlib
import re

HOST = "0.0.0.0"
PORT = 9101

# Recovered from the capture
KEY = bytes.fromhex("5f8fa92578f255e2aafe0c")

CHALLENGE_HANDLE = "0x0030"
COMMAND_HANDLE = "0x0033"
STATUS_HANDLE = "0x0035"

# Highest command counter in the capture was 0x02e2.
# Start above it.
counter = 0x02e3

# Captured command opcodes alternate between 0x01 and 0x02.
# Use 0x01 for the unlock command.
UNLOCK_OPCODE = 0x01


def build_frame(opcode, count, challenge):
    # First 7 plaintext bytes:
    # opcode (1) + counter (2) + challenge (4)
    plaintext = (
        bytes([opcode])
        + count.to_bytes(2, byteorder="little")
        + challenge
    )

    # CRC-32 of those 7 bytes, little-endian
    crc = zlib.crc32(plaintext).to_bytes(4, byteorder="little")

    plaintext_frame = plaintext + crc

    # XOR the complete 11-byte frame with the lock-specific key
    encrypted = bytes(
        plaintext_frame[i] ^ KEY[i]
        for i in range(11)
    )

    return encrypted


def handle_connection(conn, address):
    global counter

    print(f"\n[+] Connection from {address}")

    conn.settimeout(10)

    try:
        reader = conn.makefile("r", encoding="ascii", newline="\n")
        writer = conn.makefile("w", encoding="ascii", newline="\n")

        # Receive the challenge notification
        line = reader.readline()

        if not line:
            print("[-] No challenge received")
            return

        line = line.strip()
        print("[LOCK]", line)

        # Expected:
        # NOTIFY 0x0030 <8 hex digits>
        match = re.fullmatch(
            r"NOTIFY\s+(0x[0-9a-fA-F]+)\s+([0-9a-fA-F]{8})",
            line
        )

        if not match:
            print("[-] Invalid notification format")
            return

        challenge_handle = match.group(1).lower()
        challenge = bytes.fromhex(match.group(2))

        if challenge_handle != CHALLENGE_HANDLE.lower():
            print("[-] Unexpected challenge handle")
            return

        # Build a fresh command for this challenge
        current_counter = counter
        frame = build_frame(
            UNLOCK_OPCODE,
            current_counter,
            challenge
        )

        message = (
            f"WRITE {COMMAND_HANDLE} {frame.hex()}\n"
        )

        writer.write(message)
        writer.flush()

        print(f"[APP] {message.strip()}")
        print(f"[+] Counter used: 0x{current_counter:04x}")

        # Never reuse a counter
        counter += 1

        # Receive the lock's status notification
        status_line = reader.readline()

        if status_line:
            status_line = status_line.strip()
            print("[LOCK]", status_line)

            status_match = re.fullmatch(
                r"NOTIFY\s+(0x[0-9a-fA-F]+)\s+([0-9a-fA-F]{22})",
                status_line
            )

            if status_match:
                status_handle = status_match.group(1).lower()
                encrypted_status = bytes.fromhex(status_match.group(2))

                if status_handle == STATUS_HANDLE.lower():
                    decrypted_status = bytes(
                        encrypted_status[i] ^ KEY[i]
                        for i in range(11)
                    )

                    print("[+] Decrypted status:",
                          decrypted_status.hex())

                    if decrypted_status[0] == 0x00:
                        print("[SUCCESS] Lock accepted the command!")
                    else:
                        print("[!] Lock returned a non-zero status")
                else:
                    print("[-] Unexpected status handle")
            else:
                print("[-] Status notification has an unexpected format")
        else:
            print("[-] No status notification received")

    except socket.timeout:
        print("[-] Connection timed out")
    except Exception as error:
        print("[-] Error:", error)
    finally:
        conn.close()
        print("[+] Connection closed")


def main():
    print(f"[*] SmartLock app emulator listening on port {PORT}")
    print(f"[*] Initial counter: 0x{counter:04x}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(5)

        print("[+] Waiting for the checker...")

        while True:
            conn, address = server.accept()
            handle_connection(conn, address)


if __name__ == "__main__":
    main()
