
import struct
import uuid
from pathlib import Path
from collections import Counter

# 1. PCAP FILE PARSING

# PCAP file located in the same folder as this script
pcap_file = Path(__file__).parent / "capture-7.pcap"

with open(pcap_file, "rb") as file:
    data = file.read()

# Skip the 24-byte PCAP global header
offset = 24
packets = []

# Extract individual packets
while offset < len(data):

    if offset + 16 > len(data):
        raise ValueError("Incomplete PCAP packet header")

    timestamp_sec, timestamp_usec, included_len, original_len = (
        struct.unpack_from("<IIII", data, offset)
    )

    offset += 16

    if offset + included_len > len(data):
        raise ValueError("Incomplete PCAP packet data")

    packet = data[offset:offset + included_len]
    packets.append(packet)

    offset += included_len

print("PCAP file loaded successfully!")
print("Total packets:", len(packets))


# 2. TARGET DEVICE IDENTIFICATION

# Standard BLE advertising access address
ADV_ACCESS_ADDRESS = bytes.fromhex("D6 BE 89 8E")

# Target device advertising address
TARGET_ADDRESS = bytes.fromhex("4D AA C9 34 2D 58")

target_packets = []

for index, packet in enumerate(packets):

    # The capture contains a 10-byte RF metadata header
    if len(packet) < 16:
        continue

    access_address = packet[10:14]
    advertiser_address = packet[16:22]

    if (
        access_address == ADV_ACCESS_ADDRESS
        and advertiser_address == TARGET_ADDRESS
    ):
        target_packets.append(index)

print("\nTarget device: ENV-MeetingRoom")
print("Advertising address: 4D:AA:C9:34:2D:58")
print("Advertising packets found:", len(target_packets))
print("Packet numbers:", target_packets)


# 3. CONNECTION IDENTIFICATION

connect_packets = []

for index, packet in enumerate(packets):

    if len(packet) < 52:
        continue

    access_address = packet[10:14]
    pdu_header = packet[14]

    # CONNECT_IND has PDU type 0x05
    pdu_type = pdu_header & 0x0F

    if access_address == ADV_ACCESS_ADDRESS and pdu_type == 0x05:

        # New connection access address
        connection_address = packet[28:32]

        connect_packets.append(
            (index, connection_address)
        )

print("\nCONNECT_IND packets:")

for index, connection_address in connect_packets:

    connection_value = int.from_bytes(
        connection_address, "little"
    )

    print("Packet:", index)
    print(
        "Connection access address:",
        f"0x{connection_value:08X}"
    )


# 4. TARGET CONNECTION FILTERING

# Target connection access address (little-endian)
TARGET_CONNECTION = bytes.fromhex("76 85 B0 2A")

connection_packets = []

for index, packet in enumerate(packets):

    if len(packet) < 14:
        continue

    access_address = packet[10:14]

    if access_address == TARGET_CONNECTION:
        connection_packets.append((index, packet))

print("\nTarget connection analysis")
print("Connection access address: 0x2AB08576")
print("Total connection packets:", len(connection_packets))

print("\nFirst 10 matching packets:")

for index, packet in connection_packets[:10]:
    print(f"Packet {index}: {packet.hex()}")


# 5. ATT/GATT PACKET EXTRACTION

att_opcodes = {
    0x01: "Error Response",
    0x02: "Exchange MTU Request",
    0x03: "Exchange MTU Response",
    0x08: "Read By Type Request",
    0x09: "Read By Type Response",
    0x10: "Read By Group Type Request",
    0x11: "Read By Group Type Response",
    0x12: "Write Request",
    0x13: "Write Response",
    0x1B: "Handle Value Notification"
}

att_packets = []

for index, packet in connection_packets:

    # BLE Data PDU: LLID and payload length
    llid = packet[14] & 0x03
    payload_length = packet[15]

    # Only process complete L2CAP start packets
    if llid != 0x02:
        continue

    payload = packet[16:16 + payload_length]

    if len(payload) < 4:
        continue

    # L2CAP header
    l2cap_length = int.from_bytes(payload[0:2], "little")
    cid = int.from_bytes(payload[2:4], "little")

    # ATT uses L2CAP CID 0x0004
    if cid != 0x0004:
        continue

    if len(payload) < 4 + l2cap_length or l2cap_length == 0:
        continue

    att = payload[4:4 + l2cap_length]
    opcode = att[0]

    att_packets.append((index, opcode, att))

print("\nATT/GATT packets identified:", len(att_packets))

print("\nGATT discovery messages:")

for index, opcode, att in att_packets:

    if opcode in (0x08, 0x09, 0x10, 0x11):

        name = att_opcodes.get(opcode, "Unknown")

        print(
            f"Packet {index}: {name} | "
            f"Opcode: 0x{opcode:02X} | "
            f"Data: {att.hex()}"
        )


# 6. CHARACTERISTIC DISCOVERY

print("\nCharacteristic declarations:")

for index, opcode, att in att_packets:

    if opcode != 0x09 or len(att) < 2:
        continue

    entry_length = att[1]

    # Characteristic declaration entries
    if entry_length != 21:
        continue

    offset = 2

    while offset + entry_length <= len(att):

        declaration_handle = int.from_bytes(
            att[offset:offset + 2], "little"
        )

        properties = att[offset + 2]

        value_handle = int.from_bytes(
            att[offset + 3:offset + 5], "little"
        )

        uuid_bytes = att[offset + 5:offset + 21]

        # Convert Bluetooth UUID bytes to standard representation
        characteristic_uuid = str(
            uuid.UUID(bytes=uuid_bytes[::-1])
        )

        print(f"\nPacket: {index}")
        print(f"Declaration handle: 0x{declaration_handle:04X}")
        print(f"Properties: 0x{properties:02X}")
        print(f"Value handle: 0x{value_handle:04X}")
        print(f"UUID: {characteristic_uuid}")

        offset += entry_length


# 7. LOG DATA NOTIFICATION EXTRACTION

# Target Log Data characteristic value handle
TARGET_HANDLE = 0x002D

notifications = []

for index, opcode, att in att_packets:

    # Handle Value Notification
    if opcode != 0x1B:
        continue

    if len(att) < 3:
        continue

    # Extract the attribute handle
    handle = int.from_bytes(att[1:3], "little")

    if handle == TARGET_HANDLE:

        # Extract notification value
        value = att[3:]

        notifications.append((index, value))

print("\nLog Data notifications")
print("Total notifications:", len(notifications))

for index, value in notifications[:10]:
    print(f"Packet {index}: {value.hex()}")


# 8. LOG FRAGMENT RECONSTRUCTION

pieces = {}

for index, value in notifications:

    if len(value) < 2:
        continue

    # First 2 bytes = sequence number
    seq = int.from_bytes(value[:2], "little")

    # Remaining bytes = text fragment
    text_fragment = value[2:]

    if seq not in pieces:
        pieces[seq] = text_fragment

    elif pieces[seq] != text_fragment:
        print(
            f"WARNING: Conflicting duplicate "
            f"for sequence {seq}"
        )

# Check that notifications were found
if not pieces:
    raise ValueError("No valid log fragments were extracted")

# Sort fragments by sequence number
ordered_sequences = sorted(pieces.keys())

# Identify missing sequence numbers
expected_sequences = set(
    range(
        ordered_sequences[0],
        ordered_sequences[-1] + 1
    )
)

missing_sequences = sorted(
    expected_sequences - set(ordered_sequences)
)

# Reconstruct the complete log
reconstructed_log = b"".join(
    pieces[seq] for seq in ordered_sequences
)

print("\nLog reconstruction")

print("Total notifications:", len(notifications))
print("Unique sequence numbers:", len(pieces))
print("Duplicate notifications:", len(notifications) - len(pieces))

print(
    "Sequence range:",
    ordered_sequences[0],
    "-",
    ordered_sequences[-1]
)

print("Missing sequence numbers:", missing_sequences)

print(
    "Reconstructed log size:",
    len(reconstructed_log),
    "bytes"
)

print("\nReconstructed log:")

print(
    reconstructed_log.decode(
        "utf-8",
        errors="replace"
    )
)


# 9. DUPLICATE SEQUENCE NUMBER ANALYSIS

sequence_counts = Counter(
    int.from_bytes(value[:2], "little")
    for _, value in notifications
    if len(value) >= 2
)

print("\nDuplicate sequence numbers:")

for seq, count in sorted(sequence_counts.items()):

    if count > 1:
        print(f"Sequence {seq}: {count} occurrences")


# 10. INVESTIGATION SUMMARY

print("\n========== INVESTIGATION SUMMARY ==========")

print("Target device: ENV-MeetingRoom")
print("Connection access address: 0x2AB08576")
print("ATT/GATT packets:", len(att_packets))
print("Log Data notifications:", len(notifications))
print("Unique fragments:", len(pieces))
print("Duplicate notifications:", len(notifications) - len(pieces))
print("Missing sequence numbers:", len(missing_sequences))
print("Reconstructed log size:", len(reconstructed_log), "bytes")

print("\nInvestigation completed successfully.")
