# Challenge 3 – HTTPS: TLS, Session and mTLS

## 1. Objective

The objective of this challenge was to implement secure HTTP communication using HTTPS and TLS, introduce session-based authentication using cookies, and configure Mutual TLS (mTLS) to authenticate both the server and the client.

The implementation consists of two HTTPS servers:

- **Port 8443:** HTTPS server with login and session-cookie authentication.
- **Port 8444:** mTLS server requiring clients to present a valid certificate signed by the course Certificate Authority (CA).

## 2. HTTPS and TLS Configuration

The first server listens on port `8443` and uses Python's `http.server` and `ssl` modules.

The server loads its certificate and private key:

```python
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

context.load_cert_chain(
    certfile="server.crt",
    keyfile="server.key"
)
```

The server socket is then wrapped with TLS:

```python
server.socket = context.wrap_socket(
    server.socket,
    server_side=True
)
```

This enables encrypted HTTPS communication.

The server uses:
- `server.crt`: the server's public certificate.
- `server.key`: the server's private key.

The certificate must include `server.netsec.lab` in its DNS Subject Alternative Names (SAN).

### Supported route

| Method | Endpoint | Expected response |
|---|---|---|
| GET | `/` | 200 OK |

## 3. Login and Session Cookie Authentication

The second part implements session-based authentication on port `8443`.

### 3.1 Login

The client sends a POST request to `/login` with a JSON body:

```json
{
    "user": "Walid",
    "password": "netsec"
}
```

The server checks whether the password matches `netsec`.

- If the password is incorrect, the server returns `401 Unauthorized` without creating a session cookie.
- If the password is correct, the server generates a secure session ID using `secrets.token_urlsafe(32)` and stores the relationship between the session ID and username in the `sessions` dictionary.

The server then returns `200 OK` with a session cookie:

```http
Set-Cookie: session=<session_id>; Secure; HttpOnly; Path=/
```

The cookie uses:
- **Secure:** sent by the browser only over secure connections.
- **HttpOnly:** prevents JavaScript from accessing the cookie.
- **Path=/:** makes the cookie applicable to all paths on the same host.

### 3.2 Session Verification

The server uses the `SimpleCookie` module to read the cookie sent by the client.

The `get_user_from_session()` method extracts the session ID and searches for it in the server-side `sessions` dictionary.

### 3.3 User Information

The client sends:

```http
GET /me
```

The server checks the session cookie:

- Valid session: returns `200 OK` with JSON containing the username.
- Missing or invalid session: returns `401 Unauthorized`.

Example successful response:

```json
{
    "user": "Walid"
}
```

## 4. Mutual TLS (mTLS)

The third part implements Mutual TLS on port `8444`.

Unlike normal HTTPS, where the server presents its certificate to authenticate itself to the client, mTLS requires both parties to authenticate their identities using certificates.

### 4.1 Certificate Configuration

The mTLS server uses the same server certificate and private key as the HTTPS server.

It also loads the course CA certificate:

```python
mtls_context.load_verify_locations(cafile="ca.crt")
```

This configures the server to trust client certificates signed by the course CA.

Client certificate authentication is made mandatory with:

```python
mtls_context.verify_mode = ssl.CERT_REQUIRED
```

Consequently:
- A client without a certificate is rejected.
- A client with a certificate signed by an untrusted CA is rejected.
- A client with a valid certificate signed by the trusted CA can establish the connection.

### 4.2 Identifying the Client

The `/whoami` endpoint retrieves the client's certificate:

```python
cert = self.connection.getpeercert()
```

The server then extracts the certificate's Common Name (CN) from its subject.

If no Common Name is found, the server returns `400 Bad Request`.

Otherwise, it returns `200 OK` with the client's Common Name as plain text.

Example:

```http
GET /whoami
```

Example response:

```text
Walid
```

## 5. Running the Server

The implementation requires Python 3 and the following files in the same working directory:

```text
https_server.py
server.crt
server.key
ca.crt
```

Run the server with:

```bash
python https_server.py
```

Both servers are started simultaneously:
- HTTPS server on port `8443`.
- mTLS server on port `8444`.

The HTTPS server runs in a separate daemon thread, while the mTLS server runs in the main thread.

**Security note:** `server.key` is a private key and must not be committed to the GitHub repository.

## 6. Key Concepts

This challenge provided practical experience with:

- HTTPS and TLS encryption.
- SSL/TLS contexts and server certificates.
- Certificate Authorities (CA) and certificate validation.
- Session-based authentication.
- Secure and HttpOnly cookies.
- Mutual TLS authentication.
- Client certificate inspection and Common Name extraction.
- Running multiple secure servers simultaneously.