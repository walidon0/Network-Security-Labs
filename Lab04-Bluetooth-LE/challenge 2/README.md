# Lab 4 – Challenge 2: Smart Lock

## 1. Objective

The objective of this challenge was to analyze a Bluetooth Low Energy (BLE) packet capture, recover the smart lock's custom command format and lock-specific key, and build an app emulator that could unlock the lock.

The live checker connected to the app emulator over a line-based TCP bridge. It sent a new challenge on each connection, so the app had to construct a fresh command for both unlock attempts.

## 2. Tools and Materials

- Python 3
- Custom app emulator (`smartlock.py`)
- TCP listener for inspecting connections (`test_server.py`)
- BLE packet capture (`capture-7.pcap`)
- Wireshark (optional, for packet inspection)

The app emulator uses the following Python standard-library modules:

- `socket`: to listen for and communicate with the checker.
- `zlib`: to calculate the CRC-32 value.
- `re`: to validate challenge and status messages.

No external Python libraries are required.

## 3. Technical Background

### 3.1 BLE Application-Level Commands

The lock does not use Bluetooth pairing to protect its commands. Instead, the owner's application constructs a custom command frame and writes it to a GATT characteristic.

The vendor's described command contains an opcode, a counter, a challenge, and a CRC-32 value. The complete frame is then obfuscated using a key specific to the lock.

### 3.2 Challenge and Counter

The lock sends a fresh four-byte challenge for each connection. The app must include that challenge in its response. The counter must also be greater than any counter previously accepted by the lock.

These values make captured commands unsuitable for direct replay, but they do not prevent an attacker from constructing new commands if the format and key can be recovered.

### 3.3 CRC-32

CRC-32 is an error-detection checksum. It can detect accidental changes to data, but it is not a cryptographic message authentication code and does not prove who created a frame.

## 4. Capture Analysis and Protocol Recovery

The supplied capture showed the owner's app locking and unlocking the device. Comparing the command and status writes across those exchanges made it possible to determine the command structure, handles, key, counter behavior, and unlock opcode used by the emulator.

The recovered GATT handles are:

| Purpose | Handle |
|---|---|
| Challenge notification | `0x0030` |
| Command write | `0x0033` |
| Status notification | `0x0035` |

The app emulator uses the recovered lock-specific key:

`5f8fa92578f255e2aafe0c`

The highest command counter observed in the capture was `0x02e2`, so the emulator starts at `0x02e3`.

## 5. Command Frame Layout

The command is 11 bytes long. Before applying the XOR key, its fields are:

| Byte offsets | Field | Encoding |
|---|---|---|
| 0 | Opcode | `0x01` for unlock |
| 1–2 | Counter | 16-bit little-endian integer |
| 3–6 | Challenge | Four bytes supplied by the lock |
| 7–10 | CRC-32 | CRC-32 of bytes 0–6, stored little-endian |

After constructing these 11 bytes, the emulator XORs every byte with the corresponding byte of the recovered 11-byte key. The resulting 22 hexadecimal characters are sent to the lock bridge.

## 6. Live Bridge Message Format

The checker communicates with the app using newline-terminated text messages. A connection follows this exchange:

```text
NOTIFY 0x0030 <8 hexadecimal challenge digits>
WRITE 0x0033 <22 hexadecimal command-frame digits>
NOTIFY 0x0035 <22 hexadecimal status-frame digits>
```

The checker opens two connections with different challenges. The emulator reads each challenge and builds a new command frame for that connection.

## 7. App Emulator Implementation

The `smartlock.py` program performs the following operations:

1. Listens on TCP port `9101` on all network interfaces.
2. Accepts a checker connection and reads the challenge notification.
3. Validates the message format and challenge handle (`0x0030`).
4. Builds the command using opcode `0x01`, the current counter, and the received challenge.
5. Calculates the CRC-32, XORs the frame with the recovered key, and sends it to command handle `0x0033`.
6. Increments the counter so that the next connection uses a different value.
7. Reads the status notification, checks handle `0x0035`, decrypts the status frame, and reports success if its first byte is `0x00`.

The emulator handles checker connections sequentially. Run it in the lab environment with:

```bash
python smartlock.py
```

Keep it running while the checker connects to port `9101` on the VPN address.

## 8. Test Results

The live checker completed both unlock attempts successfully:

- **First unlock:** passed.
- **Second unlock with a new challenge:** passed.

The second successful attempt confirms that the emulator constructed a fresh frame using the challenge received on the new connection rather than replaying a captured frame.

## 9. Security Analysis

The challenge demonstrates that CRC-32 does not provide command authenticity. Once the command format and XOR key were recovered from the capture, the app emulator could calculate a valid checksum and produce commands for fresh challenges.

XOR obfuscation with a reusable key is not a substitute for authenticated encryption or a message authentication code. A production design should use a standard cryptographic protocol, sound key management, and carefully designed replay protection.

The emulator binds to `0.0.0.0`, making it reachable on every network interface. It should be run only in the intended lab network.

## 10. Python Implementation

The challenge solution is implemented in `smartlock.py`. Its `build_frame()` function constructs the plaintext fields, calculates CRC-32, and XORs the complete frame with the recovered key. Its connection handler processes the challenge and status messages for each checker connection.

The `test_server.py` file is a basic TCP listener that prints incoming data. It is useful for inspecting the line-based bridge messages, but it does not validate commands or emulate the lock's acceptance behavior.

## 11. Conclusion

The challenge was solved by recovering the smart lock's command structure, key, handles, and counter behavior from the BLE capture. The app emulator then generated a command from each fresh challenge and received successful status responses for both unlock attempts.

The exercise demonstrates why a checksum and custom XOR obfuscation do not provide cryptographic command authentication. A secure design must use established cryptographic mechanisms to protect commands and their integrity.

**Final result: Challenge solved successfully.**
