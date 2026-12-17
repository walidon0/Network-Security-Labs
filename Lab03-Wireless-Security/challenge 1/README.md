# Lab 3 – Challenge 1: Crack the Office Wi-Fi

## 1. Objective

Recover the WPA2-Personal passphrase for `Acme-WiFi`, decrypt the captured traffic, and find the flag sent to the intranet. The capture contains multiple nearby networks and several EAPOL exchanges, so the target network and a complete associated station handshake must be identified.

## 2. Tools and Materials

- Ubuntu 26.04.1 LTS on WSL2
- `hcxpcapngtool` from hcxtools (7.1.0), to extract handshake records in Hashcat 22000 format
- Hashcat (7.1.2), to test the passphrase pattern against the captured handshake MIC
- Wireshark/TShark on Windows, to decrypt the WLAN traffic and inspect the HTTP request
- Capture: `capture-7.pcap`

The capture was processed with the challenge's recommended cracking tools. The supplied Python helper scripts are not part of the documented cracking or decryption procedure.

## 3. WPA2-PSK Background

WPA2-Personal derives a 256-bit Pairwise Master Key (PMK) from the passphrase and SSID:

```text
PMK = PBKDF2-HMAC-SHA1(passphrase, SSID, 4096 iterations, 32 bytes)
```

The 4-way handshake provides the AP and station nonces, both device MAC addresses, and a message integrity code (MIC). These values let Hashcat test each candidate offline. A matching MIC confirms a candidate for that handshake. The derived Pairwise Transient Key also contains the Temporal Key used to decrypt CCMP-protected data frames.

## 4. Identify the Target Network and Handshake

The capture includes two similarly named networks:

| SSID | BSSID | Decision |
|---|---|---|
| `Acme-WiFi` | `00:1a:1e:c1:76:50` | Target network; exact spelling from the challenge |
| `Acme_WiFi` | `74:83:c2:c1:88:7f` | Separate network with an underscore |

The complete target handshake used for validation belongs to station `8c:85:90:9c:e0:0c` and AP `00:1a:1e:c1:76:50`. The capture also has an incomplete exchange for station `8c:85:90:52:4d:ce`; it does not contain a complete associated handshake. This matters because the capture has multiple candidate exchanges and Hashcat can validate a candidate against any extracted record, including a partial exchange.

## 5. Extract the Handshake and Recover the Passphrase

The challenge policy restricts the passphrase to `Acme` followed by six digits. From Ubuntu, change to the challenge directory and extract the handshake records:

```bash
cd "/mnt/c/Users/NSC Info/Downloads/networks security/Network-Security-Labs/Lab03-Wireless-Security/challenge 1"
hcxpcapngtool -o /tmp/lab3-challenge1.22000 capture-7.pcap
```

Hashcat mode `22000` handles WPA-PBKDF2-PMKID+EAPOL records. The mask `Acme?d?d?d?d?d?d` tests all one million candidates matching the stated policy:

```bash
hashcat -m 22000 -a 3 /tmp/lab3-challenge1.22000 \
  "Acme?d?d?d?d?d?d" \
  --potfile-path /tmp/lab3-challenge1.potfile
```

To display the recovered candidates:

```bash
hashcat --show -m 22000 /tmp/lab3-challenge1.22000 \
  --potfile-path /tmp/lab3-challenge1.potfile
```

Hashcat recovered `Acme676196` for the complete target-network handshake. A different candidate appeared for the incomplete exchange; it was not used because that station's capture did not include a complete associated handshake. The correct passphrase was also returned for another complete station handshake on the target network.

**Recovered passphrase:** `Acme676196`

## 6. Decrypt the Traffic with TShark

With Wireshark installed on Windows, TShark can use the recovered WPA-PWD key to decrypt the capture. Run this from the repository root in PowerShell:

```powershell
& 'C:\Program Files\Wireshark\tshark.exe' `
  -r '.\Lab03-Wireless-Security\challenge 1\capture-7.pcap' `
  -o wlan.enable_decryption:TRUE `
  -o 'uat:80211_keys:"wpa-pwd","Acme676196:Acme-WiFi"' `
  -Y 'http.request.method == "POST"' `
  -T fields -E header=y -E separator=, -E occurrence=f `
  -e frame.number -e wlan.ta -e ip.src -e http.request.uri -e http.file_data
```

TShark showed a POST request at frame 1201 from station `8c:85:90:9c:e0:0c` to `/api/notes`. The exported HTTP body was hexadecimal; interpreting it as ASCII gives:

```text
Wi-Fi audit, remember: netsec{81633e18c549f8cab9462eedef7edd0f}
```

## 7. Flag

`netsec{81633e18c549f8cab9462eedef7edd0f}`

## 8. Security Lesson

A captured WPA2 handshake lets an attacker verify password guesses offline. A predictable password policy makes the search space small enough to test. WPA2's handshake MIC validates a passphrase candidate, while CCMP protects data only when the underlying key remains secret. Use a long, unique, randomly generated passphrase rather than a predictable format.

## 9. Conclusion

The target AP was distinguished from a similarly named network. `hcxpcapngtool` extracted the handshake data, Hashcat found the passphrase from the allowed one-million-candidate pattern, and TShark decrypted the captured traffic. The decrypted HTTP POST contained the employee's flag.

**Result: Challenge solved successfully.**
