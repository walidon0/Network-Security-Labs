# Lab 3 – Challenge 2: Key Reinstallation (KRACK)

## 1. Objective

The objective was to analyze a WPA2 capture of the `Acme-WiFi` network and recover the employee's login password without attempting to crack the long, random Wi-Fi passphrase.

The capture contains an expense-form upload before a KRACK key reinstallation, followed by an intranet login. The expense form is public and supplied as known plaintext. The analysis uses the repeated CCMP packet number to recover the later login request.

## 2. Tools and Materials

- Windows 11
- Wireshark 5.0.0 `tshark.exe`
- Python 3.15 standard library
- Packet capture (`capture-7.pcap`)
- Public known-plaintext file (`expense-form.txt`)
- Analysis script (`recover_krack.py`)

No Wi-Fi password cracking was performed. Scapy and additional packages were not required: `tshark` exported the selected encrypted frame bodies, and Python's built-in libraries performed the XOR recovery.

## 3. Technical Background

### 3.1 CCMP Packet Numbers

CCMP uses AES-CCM to protect 802.11 data frames. Its counter-mode keystream is tied to the temporal key, transmitter address, traffic priority, and packet number (PN). For the same key and transmitter, a repeated PN repeats the keystream.

If two ciphertexts use the same keystream, then:

```text
C1 XOR C2 = P1 XOR P2
```

When one plaintext is known, the keystream can be recovered for those bytes and applied to the other ciphertext. This exposes the other plaintext without recovering the WPA2 passphrase or temporal key.

### 3.2 KRACK Key Reinstallation

The 4-way handshake's message 3 carries key-installation information. If a vulnerable client accepts a replayed message 3, it can reinstall the already-active key and reset its transmit PN. The same key and PN then produce a repeated CCMP keystream.

## 4. Network and Handshake Identification

The target access point and employee phone were identified from the EAPOL exchanges:

| Field | Value |
|---|---|
| SSID | `Acme-WiFi` |
| Access point BSSID | `00:1a:1e:66:b9:77` |
| Employee station | `f0:18:98:b3:ea:c5` |
| Initial handshake | Frames 50, 51, 53, and 54 |

The initial exchange includes message 1 and message 2 with replay counter 1, followed by message 3 and message 4 with replay counter 2. The AP sends another message 3 at frame 294 and the station responds at frame 295. Message 3 at frame 53 and the later message 3 have the same ANonce (`9ed54551c0a28b37ff10b5e35ec4f60b3e8965baa2603eec65c995e723f7911a`), so the key material is the same; the EAPOL replay counter advances from 2 to 3. After the later message 3, the station's transmit PN returns to 1 at frame 314, consistent with reinstalling the active key.

## 5. Repeated Nonce Evidence

The protected-frame list showed the employee station transmitting PN `0xC` twice:

| Frame | Time (s) | Transmitter | PN | Length | Interpretation |
|---:|---:|---|---:|---:|---|
| 190 | 15.630632 | `f0:18:98:b3:ea:c5` | `0xC` | 1463 bytes | Expense-form upload, before the later message 3 |
| 385 | 31.957912 | `f0:18:98:b3:ea:c5` | `0xC` | 279 bytes | Later login request after the PN reset |

These are distinct frames with different lengths and contents, from the same transmitter, using the same PN. This differs from frames 361 and 362, which are a retry of the same PN 9 frame; a normal retransmission is not evidence of a new application message encrypted after a key reinstall.

## 6. Known-Plaintext XOR Recovery

Frame 190 contains the supplied 1,367-byte expense form. The `data.data` field exported by `tshark` contains the encrypted body after the CCMP header. The first 48 bytes of that body are the LLC/SNAP, IPv4, and TCP headers. The final 8 bytes are the CCMP MIC. The expense-form bytes therefore align at body offset 48.

The analysis derived the keystream for the known form bytes with:

```text
keystream = ciphertext(frame 190, offset 48) XOR expense-form.txt
```

The same keystream bytes were then applied at offset 48 in frame 385. The recovered TCP payload was:

```http
POST /login HTTP/1.1
Host: intranet.acme.test
Content-Type: application/x-www-form-urlencoded
Content-Length: 64

user=l.ferrari&password=netsec{70eca2ca80d5ef3d005ee0412f0bb273}
```

## 7. Flag Recovery

The password in the recovered login request is the challenge flag:

**Recovered flag:**

`netsec{70eca2ca80d5ef3d005ee0412f0bb273}`

## 8. Reproduction

From this directory, list protected frame numbers, transmitters, packet numbers, retry flags, and lengths with Wireshark's `tshark`:

```powershell
& "C:\Program Files\Wireshark\tshark.exe" -r .\capture-7.pcap `
  -Y "wlan.fc.protected == 1" -T fields `
  -e frame.number -e wlan.ta -e wlan.ccmp.extiv -e wlan.fc.retry -e frame.len
```

Run the recovery script with Python:

```powershell
python .\recover_krack.py
```

The script asks `tshark` to export `data.data` from frames 190 and 385, checks that they share the employee station and PN `0xC`, verifies that the donor body length matches the known form, derives the keystream, and prints the recovered login request and flag.

## 9. Security Lesson

CCMP's packet number must never repeat under the same temporal key and transmitter. Reinstalling an active key can reset the packet number, allowing nonce reuse. A known plaintext can then expose bytes from another encrypted frame, even when the WPA2 passphrase is strong and remains unknown.

Clients should correctly track key installation and reject replayed handshake messages. Network defenders should keep wireless clients and access points updated against KRACK-class vulnerabilities.

## 10. Conclusion

The capture showed a later message 3 followed by a reset in the employee station's transmit PN. Frames 190 and 385 reused PN `0xC` under the same active connection. Using the public expense form as known plaintext recovered the keystream needed to decrypt the employee's later login request.

**Final result: Challenge solved successfully.**

## 11. References

- Mathy Vanhoef and Frank Piessens, [Key Reinstallation Attacks: Forcing Nonce Reuse in WPA2](https://www.krackattacks.com/), CCS 2017.
- IEEE 802.11-2020, §12.5.3, *CTR with CBC-MAC Protocol (CCMP)*.
