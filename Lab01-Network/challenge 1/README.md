# Challenge 1 – TCP Line-Based Server

## 1. Objective

The objective of this challenge was to implement a TCP server in Python
that supports a simple text-based communication protocol.

The server must be able to:
- Accept multiple client connections.
- Process commands and return the appropriate responses.
- Maintain a shared key-value storage.
- Handle multiple commands in one connection.
- Correctly process messages that arrive in separate TCP segments.

## 2. Communication Protocol

The server uses a line-based text protocol over TCP. Each command must end
with a newline character (`\n`), and the server sends one response for
each complete command.

### Supported Commands

| Command | Description | Expected Response |
|---|---|---|
| `PING` | Checks whether the server is responding. | `PONG` |
| `ECHO <text>` | Returns the text provided by the client. | `<text>` |
| `SET <key> <value>` | Stores a value associated with a key. | `OK` |
| `GET <key>` | Retrieves the value associated with a key. | Stored value or `NOT_FOUND` |
| Unknown command | Handles unsupported commands. | `ERR` |

### Error Handling

The server returns `ERR` when it receives an unknown command or an
incomplete `SET` or `GET` command.

If a requested key does not exist, the server returns `NOT_FOUND`.

## 3. Server Implementation

The server was implemented using Python's `socket` and `threading` modules.

### 3.1 TCP Socket Setup

The server creates a TCP socket, binds it to the configured IP address and port 9001, and starts listening for incoming connections.

### 3.2 Command Processing

A dedicated function, `handle_client()`, processes commands received from each connected client.

The function supports:
- `PING`: sends `PONG`.
- `ECHO`: extracts and returns the provided text.
- `SET`: stores a key-value pair in the shared dictionary.
- `GET`: retrieves a value or returns `NOT_FOUND`.

### 3.3 Message Framing

TCP provides a continuous stream of bytes rather than separate messages. Therefore, the server uses a buffer and newline (`\n`) delimiter to identify complete commands.

If a message arrives in multiple parts, the server keeps the incomplete data in the buffer until the remaining data arrives.

If multiple commands arrive together, the server processes them individually.

### 3.4 Concurrent Connections

The server uses Python's `threading` module to handle multiple clients concurrently.

Each accepted connection is assigned a separate thread running `handle_client()`.

### 3.5 Shared Storage and Synchronization

A global Python dictionary stores key-value pairs shared between all client connections.

A `threading.Lock()` protects access to this dictionary during `SET` and `GET` operations, preventing simultaneous access by multiple threads.

## 4. Running the Server

### Requirements

- Python 3
- No external Python packages are required.

### Start the Server

**Note:** The server uses a configured IP address (`HOST`). This address
may need to be changed depending on the network interface of the machine
running the server.

Open a terminal in the challenge directory and run:

    python server.py

The server starts listening for incoming TCP connections on the configured IP address and port `9001`.

### Testing

The server was tested using the course evaluation platform, which acted as the client and sent commands to the server.

The evaluation checked the supported commands, responses, message framing, and handling of multiple client connections.

The repository also includes a `client.py` script intended as a local testing utility.

## 5. Key Concepts

This challenge demonstrates the following networking concepts:

- TCP client-server communication.
- Application-layer message framing using newline delimiters.
- Buffer management for partial and combined messages.
- Concurrent client handling using threads.
- Shared data storage and thread synchronization.