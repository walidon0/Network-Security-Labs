
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import urlparse, parse_qs

notes = {}
next_id = 1


class MyHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed_url = urlparse(self.path)

        # Route 1: Home
        if parsed_url.path == "/":
            self.send_response(200)
            self.end_headers()

        # Route 2: JSON Echo
        elif parsed_url.path == "/echo":
            query = parse_qs(parsed_url.query)
            msg = query.get("msg", [""])[0]

            response = json.dumps({"msg": msg})

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(response.encode())

        # Route 3: Get a note by ID
        elif parsed_url.path.startswith("/notes/"):
            parts = parsed_url.path.split("/")

            if len(parts) != 3 or parts[1] != "notes":
                self.send_response(404)
                self.end_headers()
                return

            try:
                note_id = int(parts[2])
            except ValueError:
                self.send_response(404)
                self.end_headers()
                return

            if note_id not in notes:
                self.send_response(404)
                self.end_headers()
                return

            response = json.dumps({
                "id": note_id,
                "text": notes[note_id]
            })

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(response.encode())

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        global next_id

        if self.path == "/notes":

            content_type = self.headers.get("Content-Type", "")

            if content_type.split(";")[0].strip().lower() != "application/json":
                self.send_response(415)
                self.end_headers()
                return

            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode()

            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                self.send_response(400)
                self.end_headers()
                return

            if not isinstance(data, dict):
                self.send_response(400)
                self.end_headers()
                return

            if "text" not in data or not isinstance(data["text"], str):
                self.send_response(400)
                self.end_headers()
                return

            note_text = data["text"]

            notes[next_id] = note_text
            response = json.dumps({"id": next_id})
            next_id += 1

            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(response.encode())

        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed_url = urlparse(self.path)
        parts = parsed_url.path.split("/")

        if len(parts) != 3 or parts[1] != "notes":
            self.send_response(404)
            self.end_headers()
            return

        try:
            note_id = int(parts[2])
        except ValueError:
            self.send_response(404)
            self.end_headers()
            return

        if note_id not in notes:
            self.send_response(404)
            self.end_headers()
            return

        del notes[note_id]

        self.send_response(204)
        self.end_headers()

    def do_PUT(self):
        if urlparse(self.path).path == "/notes":
            self.send_response(405)
        else:
            self.send_response(404)

        self.end_headers()


server = HTTPServer(("0.0.0.0", 8080), MyHandler)

print("Server running on port 8080...")

server.serve_forever()
