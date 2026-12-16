# Network Security Labs

This repository contains my implementations and documentation for the Network Security laboratory exercises.

The project focuses on practical network security concepts, including TCP socket programming, HTTP communication, TLS, mutual TLS authentication, HTTP/3, QUIC, and Tor hidden services.

## Repository Structure

```text
Network-Security-Labs/
│
├── Lab01-Network/
│   │
│   ├── challenge 1/
│   │   ├── client.py
│   │   ├── server.py
│   │   └── README.md
│   │
│   ├── challenge 2/
│   │   ├── http_server.py
│   │   └── README.md
│   │
│   ├── challenge 3/
│   │   ├── https_server.py
│   │   ├── ca.crt
│   │   ├── server.crt
│   │   └── README.md
│   │
│   ├── challenge 4/
│   │   ├── http3server.py
│   │   ├── server.py
│   │   ├── test_http3.py
│   │   ├── server.crt
│   │   └── README.md
│   │
│   └── challenge 5/
│       ├── server.py
│       ├── torrc
│       └── README.md
│
├── .gitignore
└── README.md
```

## Lab 01 – Network Security

### Challenge 1: TCP Socket Programming

Implementation of a TCP client-server application supporting:

- TCP connection handling.
- Command-based communication.
- PING and ECHO commands.
- GET and SET operations.
- Multithreading for concurrent clients.
- Thread synchronization using locks.

[Read Challenge 1 documentation](Lab01-Network/challenge%201/README.md)

### Challenge 2: HTTP Server and REST API

Implementation of an HTTP server supporting:

- HTTP request handling.
- GET, POST, DELETE, and PUT methods.
- JSON request and response processing.
- REST-style note management.
- HTTP status codes and input validation.

[Read Challenge 2 documentation](Lab01-Network/challenge%202/README.md)

### Challenge 3: HTTPS and Mutual TLS

Implementation of secure communication using TLS:

- HTTPS server.
- TLS certificates.
- Secure session cookies.
- User authentication.
- Mutual TLS (mTLS).
- Client certificate verification.

[Read Challenge 3 documentation](Lab01-Network/challenge%203/README.md)

### Challenge 4: HTTP/3 and QUIC

Implementation of an HTTP/3 server using QUIC:

- HTTP/3 communication over QUIC.
- HTTPS communication over TCP.
- Alternative Service (Alt-Svc) header.
- Protocol identification.
- SHA-256 request-body hashing.
- Concurrent request handling.

[Read Challenge 4 documentation](Lab01-Network/challenge%204/README.md)

### Challenge 5: Tor Onion Hidden Service

Implementation of a Tor v3 onion service with client authorization:

- Tor hidden-service configuration.
- Onion-service publishing.
- Client authorization.
- HTTP communication through an onion address.
- Shared state between onion and VPN HTTP servers.
- Thread synchronization.

[Read Challenge 5 documentation](Lab01-Network/challenge%205/README.md)

## Technologies and Tools

- Python 3
- TCP/IP and socket programming
- HTTP and REST
- TLS and mutual TLS
- HTTP/3 and QUIC
- Tor v3 hidden services
- Multithreading and synchronization
- JSON
- SHA-256

## Security and Sensitive Files

Sensitive files and runtime data are excluded from version control through `.gitignore`.

These include:

- Private keys.
- Authentication credentials.
- Challenge flags.
- Tor hidden-service private keys.
- Tor runtime directories.
- Python cache files and virtual environments.

Public certificates and the configuration files required to document the exercises are included where appropriate.

## Project Status

**Lab 01 – Network Security:**

- Challenge 1: Completed
- Challenge 2: Completed
- Challenge 3: Completed
- Challenge 4: Completed
- Challenge 5: Completed