
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading

# Shared state between both HTTP servers
last_token = ""
token_lock = threading.Lock()


class ChallengeHandler(BaseHTTPRequestHandler):

    def send_text(self, status, message):
        body = message.encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):

        # Onion website
        if self.server.server_port == 8080 and self.path == "/":
            self.send_text(200, "Onion service is working!")

        # VPN claim endpoint
        elif self.server.server_port == 8090 and self.path == "/claim":
            with token_lock:
                token = last_token

            self.send_text(200, token)

        else:
            self.send_text(404, "Not Found")

    def do_POST(self):

        # Only the onion service accepts claim submissions
        if self.server.server_port == 8080 and self.path == "/claim":

            global last_token

            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)

            token = body.decode("utf-8")

            with token_lock:
                last_token = token

            self.send_text(200, "Claim received!")

        else:
            self.send_text(404, "Not Found")


# Start both HTTP servers
onion_server = ThreadingHTTPServer(
    ("127.0.0.1", 8080), ChallengeHandler
)

vpn_server = ThreadingHTTPServer(
    ("10.8.0.62", 8090), ChallengeHandler
)

print("Onion backend running on 127.0.0.1:8080")
print("VPN claim server running on 10.8.0.62:8090")

# Run both servers simultaneously
threading.Thread(
    target=onion_server.serve_forever,
    daemon=True
).start()

vpn_server.serve_forever()
