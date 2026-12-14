
from http.server import HTTPServer, BaseHTTPRequestHandler
import ssl


class HTTPSHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        if self.path == "/":
            self.send_response(200)

            # Advertise HTTP/3 support
            self.send_header("Alt-Svc", 'h3=":4433"')

            self.end_headers()
            self.wfile.write(b"HTTPS over TCP is working!")

        elif self.path == "/proto":

            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Alt-Svc", 'h3=":4433"')
            self.end_headers()

            self.wfile.write(b"HTTP/1.1")    

        else:
            self.send_response(404)
            self.end_headers()


# Create TCP server on port 4433
server = HTTPServer(("0.0.0.0", 4433), HTTPSHandler)

# Configure TLS
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

context.load_cert_chain(
    certfile="server.crt",
    keyfile="server.key"
)

server.socket = context.wrap_socket(
    server.socket,
    server_side=True
)

print("HTTPS server running on TCP port 4433...")

server.serve_forever()
