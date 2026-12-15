# Challenge 4 – HTTP/3: QUIC

## 1. Objective

The objective of this challenge was to implement HTTP/3 communication using QUIC over UDP, alongside a classic HTTPS server over TCP.

The implementation consists of two servers using the same port number but different transport protocols:

- **TCP port 4433:** Classic HTTPS server.
- **UDP port 4433:** HTTP/3 server using QUIC.

The challenge also covers protocol negotiation, the Alt-Svc header, and concurrent request processing.

## 2. HTTP/3 Server Implementation

The HTTP/3 server is implemented using Python's `aioquic` library.

It uses the following components:

- `QuicConnectionProtocol`: provides QUIC connection handling.
- `QuicConfiguration`: configures QUIC and ALPN.
- `H3Connection`: handles HTTP/3 communication.
- `HeadersReceived`: processes incoming HTTP request headers.
- `DataReceived`: processes incoming request body data.

### QUIC Configuration

The server configures QUIC with HTTP/3 as its application protocol:

```python
configuration = QuicConfiguration(
    is_client=False,
    alpn_protocols=["h3"]
)
```

The server loads its TLS certificate and private key:

```python
configuration.load_cert_chain(
    "server.crt",
    "server.key"
)
```

It then starts listening on UDP port `4433`:

```python
await serve(
    "0.0.0.0",
    4433,
    configuration=configuration,
    create_protocol=HTTP3Server
)
```

The certificate must contain `server.netsec.lab` in its DNS Subject Alternative Names (SAN).

## 3. HTTP/3 Endpoints

The server implements three endpoints.

| Method | Endpoint | Description | Response |
|---|---|---|---|
| GET | `/` | Checks HTTP/3 connectivity | 200 OK |
| GET | `/proto` | Identifies the protocol | 200 OK, `HTTP/3` |
| POST | `/hash` | Calculates the SHA-256 hash of the request body | 200 OK |

### 3.1 Request Processing

The server uses `HeadersReceived` to identify the HTTP method, request path, and stream ID.

It uses `DataReceived` to collect incoming request body data.

### 3.2 SHA-256 Hashing

For every `/hash` request, the server creates a separate `bytearray` associated with the request's stream ID.

Incoming body chunks are appended to that buffer until the stream ends.

The server then calculates the SHA-256 digest:

```python
digest = hashlib.sha256(body).hexdigest()
```

The hexadecimal digest is returned in the response body.

## 4. Concurrent HTTP/3 Streams

One important feature of HTTP/3 over QUIC is the ability to handle multiple independent streams over the same connection.

The implementation maintains separate dictionaries for request information and request bodies:

```python
self.requests = {}
self.bodies = {}
```

Each stream has its own ID, allowing the server to collect and process request data independently.

This is particularly important for the `/hash` endpoint, where the checker sends multiple requests concurrently, including request bodies of up to 256 KB.

## 5. Classic HTTPS Server over TCP

Alongside the HTTP/3 server, a classic HTTPS server listens on TCP port `4433`.

It uses Python's `http.server` and `ssl` modules.

The server loads the same certificate and private key as the HTTP/3 server and wraps its TCP socket with TLS.

### Supported endpoints

| Method | Endpoint | Response |
|---|---|---|
| GET | `/` | 200 OK |
| GET | `/proto` | 200 OK, plain text `HTTP/1.1` |

The `/proto` endpoint identifies the protocol used by the classic HTTPS server.

### Alt-Svc Header

The HTTPS server advertises HTTP/3 support using:

```http
Alt-Svc: h3=":4433"
```

This informs clients that the service is also available through HTTP/3 on port `4433`.

## 6. Testing

The provided `test_http3.py` script uses `aioquic` to test the HTTP/3 server.

It performs the following tests:

1. Sends a `GET /` request.
2. Sends a `GET /proto` request.
3. Sends several `/hash` requests concurrently over the same QUIC connection.
4. Compares the received SHA-256 digests with locally calculated expected values.

The test includes different request bodies, including one of 256 KB.

The challenge evaluation completed successfully.

## 7. Running the Servers

The implementation requires Python 3 and the `aioquic` library.

The required files are:

```text
http3server.py
server.py
server.crt
server.key
```

Start the HTTP/3 server:

```bash
python http3server.py
```

Start the classic HTTPS server in a separate terminal:

```bash
python server.py
```

Ensure that UDP port `4433` and TCP port `4433` are accessible through the firewall.

**Security note:** `server.key` is a private key and must not be committed to GitHub.

## 8. Key Concepts

- HTTP/3 and QUIC.
- UDP-based transport.
- TLS and ALPN negotiation.
- HTTP/3 streams and multiplexing.
- Concurrent request processing.
- SHA-256 hashing.
- Classic HTTPS over TCP.
- Alt-Svc and alternative protocol discovery.