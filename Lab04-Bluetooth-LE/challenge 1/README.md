# Lab 4 – Challenge 1: Bluetooth Low Energy (BLE) Traffic Analysis

## 1. Objective

The objective of this challenge was to analyze a Bluetooth Low Energy (BLE) packet capture and reconstruct the history log of the environmental sensor named `ENV-MeetingRoom`.

The capture contained advertising packets, connection establishment packets, GATT discovery messages, and Handle Value Notifications. The main task was to identify the correct device, extract its Log Data characteristic notifications, reconstruct the original log, and recover the flag.

## 2. Tools and Materials

- Python 3
- Custom Python script (`lab04_challenge1.py`)
- PCAP capture (`capture-7.pcap`)
- Wireshark (optional, for packet inspection)

The Python script uses the following standard libraries:

- `struct`: to parse PCAP packet records and binary fields.
- `uuid`: to convert Bluetooth UUID bytes into their standard representation.
- `pathlib`: to locate the capture file.
- `collections.Counter`: to identify duplicate sequence numbers.

No external Python libraries were required.

## 3. Technical Background

### 3.1 BLE Advertising

BLE devices use advertising packets to announce their presence.

The standard advertising access address is:

`0x8E89BED6`

The advertising packets contain information such as the device address and device name.

### 3.2 Connection Establishment

When a central device connects to a peripheral, it sends a `CONNECT_IND` packet.

This packet establishes a new connection access address. Subsequent packets belonging to that connection use this new address.

### 3.3 ATT and GATT

The Attribute Protocol (ATT) provides communication between BLE devices through attributes identified by 16-bit handles.

The Generic Attribute Profile (GATT) organizes these attributes into services and characteristics.

The relevant ATT operations in this challenge were:

| Opcode | Operation |
|---|---|
| `0x08` | Read By Type Request |
| `0x09` | Read By Type Response |
| `0x10` | Read By Group Type Request |
| `0x11` | Read By Group Type Response |
| `0x1B` | Handle Value Notification |

### 3.4 Handle Value Notifications

The sensor transmitted its log through Handle Value Notifications.

Each notification contained:

- A 2-byte sequence number in little-endian format.
- A text fragment containing part of the original log.

The fragments arrived out of order, and some were duplicated. Therefore, they had to be reordered and deduplicated before reconstructing the log.

## 4. Target Device Identification

The first step was to identify the target sensor using its advertising packets.

The analysis identified:

| Field | Result |
|---|---|
| Device name | `ENV-MeetingRoom` |
| Advertising address | `4D:AA:C9:34:2D:58` |
| Advertising access address | `0x8E89BED6` |
| Advertising packets found | 3 |
| Packet numbers | 9, 10, 11 |

The target device was successfully identified.

## 5. Connection Identification

The next step was to locate the `CONNECT_IND` packets associated with the target device.

Two connection establishment packets were found:

| Packet number | Connection access address |
|---|---|
| 12 | `0x2AB08576` |
| 187 | `0x41B0274F` |

The first connection was selected for the investigation.

Its access address was:

`0x2AB08576`

A total of 162 packets were associated with this connection.

## 6. ATT/GATT Packet Extraction

The script extracted ATT traffic from the target connection.

The extraction process involved:

1. Identifying BLE data packets.
2. Checking the Link Layer Identifier (LLID).
3. Extracting the L2CAP header.
4. Checking that the L2CAP Channel ID was `0x0004`, which identifies ATT traffic.
5. Extracting the ATT payload and its opcode.

The analysis identified:

**95 ATT/GATT packets.**

### GATT Discovery

The GATT discovery messages included Read By Group Type and Read By Type requests and responses.

The Read By Type Response in packet 34 contained two characteristic declarations.

| Declaration handle | Properties | Value handle | UUID |
|---|---|---|---|
| `0x002C` | `0x10` (Notify) | `0x002D` | `6e400001-b5a3-f393-e0a9-e50e24dc4179` |
| `0x002F` | `0x18` (Write + Notify) | `0x0030` | `6e400002-b5a3-f393-e0a9-e50e24dc4179` |

The first characteristic matched the Log Data characteristic UUID provided in the challenge.

Its value handle was:

`0x002D`

## 7. Log Data Notification Extraction

After identifying the correct characteristic, the script extracted Handle Value Notification packets.

The extraction used:

- ATT opcode: `0x1B`
- Attribute handle: `0x002D`

The results were:

| Field | Result |
|---|---:|
| Total notifications | 66 |
| Unique sequence numbers | 62 |
| Duplicate notifications | 4 |
| Sequence range | 0–61 |

The duplicate sequence numbers were:

- Sequence 6: 2 occurrences
- Sequence 7: 2 occurrences
- Sequence 25: 2 occurrences
- Sequence 42: 2 occurrences

The script retained one fragment for each sequence number.

## 8. Log Fragment Reconstruction

Each notification contained a 2-byte sequence number followed by a text fragment.

The reconstruction process involved:

1. Reading the sequence number in little-endian format.
2. Extracting the remaining bytes as the text fragment.
3. Removing duplicate fragments.
4. Sorting fragments by sequence number.
5. Concatenating the fragments.
6. Decoding the reconstructed bytes as UTF-8.

The analysis confirmed that:

- The sequence range was 0–61.
- No sequence numbers were missing.
- There were 62 unique fragments.
- The reconstructed log size was 1,116 bytes.

### Reconstructed Log

The reconstructed log contained environmental measurements from the meeting room, including temperature, humidity, and CO₂ levels.

It also contained the following note:

`2026-11-24T12:13Z MeetingRoom NOTE projector cable missing (Rossi), code netsec{d075079205e3fe55d1aaae2b58747156}`

The note appears before the 09:00 measurement in the reconstructed output because fragments were ordered by sequence number rather than by their timestamps.

## 9. Flag Recovery

The flag was recovered directly from the reconstructed log.

**Recovered flag:**

`netsec{d075079205e3fe55d1aaae2b58747156}`

## 10. Python Implementation

The analysis was automated using the custom Python script:

`lab04_challenge1.py`

The script performs the following operations:

1. Reads and parses the PCAP file.
2. Identifies the target BLE device.
3. Extracts connection access addresses.
4. Filters packets belonging to the target connection.
5. Extracts ATT/GATT packets.
6. Discovers the relevant characteristic UUID and handle.
7. Extracts Log Data notifications.
8. Reorders and deduplicates fragments.
9. Reconstructs the original log.
10. Searches the reconstructed log for the flag.

The parser uses the capture's 10-byte RF metadata header and fixed packet offsets. These assumptions are specific to the supplied capture and are not intended to represent a universal BLE PCAP parser.

It also processes complete L2CAP start packets and does not implement general BLE Link Layer fragmentation and reassembly.

## 11. Conclusion

The challenge was successfully solved by analyzing the BLE communication between the phone and the `ENV-MeetingRoom` sensor.

The target device was identified through its advertising packets, and its connection was isolated using the connection access address. GATT discovery revealed the Log Data characteristic, allowing the notification fragments to be extracted and reconstructed.

After handling out-of-order delivery and duplicate notifications, the complete log was recovered and the flag was successfully identified.

**Final result: Challenge solved successfully.**