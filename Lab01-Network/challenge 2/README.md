# Challenge 2 – HTTP Mini API

## Objective

The objective of this challenge is to build a simple HTTP server using Python. The server listens on port `8080` and provides basic HTTP routing and REST API functionality for managing notes.

## Requirements

The server implements the following functionalities:

- `GET /` – Returns `200 OK`.
- `GET /echo?msg=<text>` – Returns the message as JSON.
- `POST /notes` – Creates a new note and returns its ID.
- `GET /notes/<id>` – Retrieves a note by its ID.
- `DELETE /notes/<id>` – Deletes a note.
- `PUT /notes` – Returns `405 Method Not Allowed`.

## Implementation

### 1. HTTP Server Setup

The server uses Python's built-in `HTTPServer` and `BaseHTTPRequestHandler` classes.

The `json` module handles JSON serialization and parsing, while `urlparse` and `parse_qs` are used to process URLs and query parameters.

Two global variables are defined:

- `notes = {}`: Stores notes using their IDs as dictionary keys.
- `next_id = 1`: Generates an incrementing ID for each new note.

### 2. GET Requests

The `do_GET()` method handles three main routes:

- **Home route (`/`):** Returns `200 OK`.
- **Echo route (`/echo`):** Extracts the `msg` parameter from the URL and returns it as JSON with `Content-Type: application/json`.
- **Get note (`/notes/<id>`):** Checks whether the ID is numeric and whether the note exists. If found, it returns the note as JSON with `200 OK`. Otherwise, it returns `404 Not Found`.

### 3. POST Requests

The `do_POST()` method handles note creation through `/notes`.

The implementation:

1. Checks that the Content-Type is `application/json`.
2. Reads the request body using the Content-Length header.
3. Parses the JSON data.
4. Validates that the JSON contains a `text` field with a string value.
5. Stores the note in the dictionary and assigns it a unique ID.
6. Returns `201 Created` with the generated ID in JSON format.

### 4. DELETE Requests

The `do_DELETE()` method handles requests to `/notes/<id>`.

It validates the note ID and checks whether the note exists. If it does, the server deletes it from the dictionary and returns `204 No Content`.

If the ID is invalid or the note does not exist, the server returns `404 Not Found`.

### 5. PUT Requests

The `do_PUT()` method handles PUT requests to `/notes` and returns `405 Method Not Allowed`.

For other paths, it returns `404 Not Found`.

## Error Handling

The server handles the following errors:

| Status Code | Description |
|---|---|
| 400 | Malformed JSON or missing/invalid `text` field |
| 404 | Unknown route or note not found |
| 405 | Unsupported PUT method on `/notes` |
| 415 | Content-Type is not `application/json` |

## Running the Server

To start the server, execute:

```bash
python http_server.py
```

The server listens on `0.0.0.0:8080`.

## Key Concepts Learned

- HTTP methods and status codes.
- URL routing and query parameter parsing.
- JSON serialization and deserialization.
- REST API design.
- HTTP headers and Content-Type validation.
- Request validation and error handling.