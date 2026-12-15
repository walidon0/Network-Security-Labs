# Challenge 5 – Onion: Hidden Service

## 1. Objective

The objective of this challenge was to publish a Tor v3 onion service and configure client authorization so that only authorized clients could access it.

The implementation also required communication between two HTTP servers:

- An onion service accessible through the Tor network.
- A VPN endpoint accessible through the assigned VPN IP address.

Both servers share the same application state, allowing a token submitted through the onion service to be retrieved through the VPN endpoint.

## 2. System Architecture

The solution consists of three main components:

1. **Tor v3 hidden service:** Publishes the local HTTP server through a `.onion` address.
2. **Onion HTTP server:** Handles website requests and token submissions.
3. **VPN HTTP server:** Provides access to the last submitted token.

The two Python HTTP servers run simultaneously and share a global variable named `last_token`.

### Network Configuration

| Component | Address | Purpose |
|---|---|---|
| Onion backend | `127.0.0.1:8080` | Handles onion website requests and token submissions |
| Tor hidden service | Virtual port `80` | Forwards requests to the onion backend |
| VPN endpoint | `10.8.0.62:8090` | Returns the last submitted token |

## 3. Tor v3 Hidden Service Configuration

The Tor configuration is defined in `torrc`.

Important directives include:

```text
SocksPort 0
Log notice stdout

HiddenServiceDir "path/to/onion_service"

HiddenServicePort 80 127.0.0.1:8080

HiddenServiceVersion 3
```

The configuration performs the following operations:

- Disables the SOCKS proxy listener.
- Displays Tor notice-level logs in the terminal.
- Specifies the directory used for hidden-service data.
- Forwards onion-service traffic on virtual port 80 to the local HTTP server on port 8080.
- Specifies version 3 of the onion service protocol.

After starting Tor and publishing the service, Tor generates a hostname ending in `.onion`.

## 4. Client Authorization

The challenge required enabling v3 client authorization using the course-provided authorization file.

The authorization file is placed inside:

```text
onion_service/
└── authorized_clients/
    └── netsec.auth
```

This configuration restricts access to authorized clients.

A client without the required authorization credentials cannot access the hidden service.

The onion service identity and client authorization credentials are managed by Tor.

**Security note:** Private onion-service keys and authorization credentials must never be published in the GitHub repository.

## 5. Python HTTP Server Implementation

The application is implemented using Python's built-in HTTP server modules:

```python
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
```

Two instances of `ThreadingHTTPServer` are created:

- The onion backend listens on `127.0.0.1:8080`.
- The VPN endpoint listens on `10.8.0.62:8090`.

The same request handler class processes requests on both servers.

### 5.1 Shared State

The application uses a global variable to store the latest submitted token:

```python
last_token = ""
token_lock = threading.Lock()
```

Both servers access this shared variable because they run within the same Python process.

A threading lock protects the variable during read and write operations, preventing simultaneous access to shared state.

### 5.2 Onion Website

The following request:

```http
GET /
```

on port `8080` returns:

```text
Onion service is working!
```

with HTTP status `200 OK`.

### 5.3 Token Submission

The checker submits a plain-text token through:

```http
POST /claim
```

on the onion service.

The server reads the request body using the `Content-Length` header:

```python
length = int(self.headers.get("Content-Length", 0))
body = self.rfile.read(length)

token = body.decode("utf-8")
```

It then updates the shared variable:

```python
with token_lock:
    last_token = token
```

After successfully storing the token, the server returns `200 OK` with the message:

```text
Claim received!
```

### 5.4 Token Retrieval

The VPN endpoint exposes:

```http
GET /claim
```

on port `8090`.

It retrieves the last submitted token:

```python
with token_lock:
    token = last_token
```

The token is returned as plain text with HTTP status `200 OK`.

This allows the checker to verify that the token received through the onion service is also available through the VPN endpoint.

## 6. Concurrent Request Handling

Both HTTP servers use `ThreadingHTTPServer`, allowing them to handle multiple requests using separate threads.

The shared variable is protected with `threading.Lock()` so that reading and updating the token are synchronized.

The onion server runs in a separate daemon thread, while the VPN server runs in the main thread.

This allows both services to operate simultaneously.

## 7. Testing and Evaluation

The challenge evaluation verified the following requirements:

| Test | Expected Result |
|---|---|
| `GET /` through the onion address | HTTP 200 |
| `POST /claim` through the onion address | HTTP 200 |
| `GET /claim` through the VPN IP | Returns the last submitted token |
| Access without client authorization | Rejected |

The evaluation completed successfully, and all tests passed.

## 8. Security Considerations

The implementation demonstrates several important security concepts:

- Tor v3 hidden services.
- Client authorization.
- Restricted access to onion services.
- Separation between local services and publicly reachable onion addresses.
- Shared application state.
- Thread synchronization.
- Protection of private cryptographic keys and credentials.

Sensitive files, including private onion-service keys, authorization credentials, flags, and Tor runtime data, are excluded from the GitHub repository.

## 9. Key Concepts

- Tor and onion services.
- Tor v3 hidden-service configuration.
- Client authorization.
- HTTP request handling.
- Shared state between server instances.
- Multithreading and synchronization.
- VPN-based communication.
- Secure handling of private credentials.