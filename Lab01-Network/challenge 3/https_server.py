
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import ssl
import secrets
import threading
from http.cookies import SimpleCookie


# Store active sessions
sessions = {}


# ==========================================
# PART 1 & 2: HTTPS + LOGIN + SESSION COOKIE
# ==========================================

class MyHandler(BaseHTTPRequestHandler):

    # Extract the username associated with a valid session cookie
    def get_user_from_session(self):
        cookie_header = self.headers.get("Cookie")

        if not cookie_header:
            return None

        cookie = SimpleCookie()
        cookie.load(cookie_header)

        if "session" not in cookie:
            return None

        session_id = cookie["session"].value

        return sessions.get(session_id)

    # Handle GET requests
    def do_GET(self):

        # GET /
        if self.path == "/":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"HTTPS is working!")

        # GET /me
        elif self.path == "/me":
            user = self.get_user_from_session()

            if user is None:
                self.send_response(401)
                self.end_headers()
                return

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            response = json.dumps({"user": user})
            self.wfile.write(response.encode())

        else:
            self.send_response(404)
            self.end_headers()

    # Handle POST requests
    def do_POST(self):

        # POST /login
        if self.path == "/login":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)

            data = json.loads(body)

            user = data["user"]
            password = data["password"]

            if password != "netsec":
                self.send_response(401)
                self.end_headers()
                return

            session_id = secrets.token_urlsafe(32)
            sessions[session_id] = user

            self.send_response(200)
            self.send_header(
                "Set-Cookie",
                f"session={session_id}; Secure; HttpOnly; Path=/"
            )
            self.end_headers()

            self.wfile.write(b"Login successful!")

        else:
            self.send_response(404)
            self.end_headers()


# ==========================================
# PART 3: MUTUAL TLS (mTLS)
# ==========================================

class MTLSHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        if self.path == "/whoami":

            # Get the certificate presented by the client
            cert = self.connection.getpeercert()

            # Extract the certificate's Common Name (CN)
            common_name = None

            for rdn in cert.get("subject", ()):
                for key, value in rdn:
                    if key == "commonName":
                        common_name = value
                        break

                if common_name is not None:
                    break

            if common_name is None:
                self.send_response(400)
                self.end_headers()
                return

            # Return the client's Common Name as plain text
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()

            self.wfile.write(common_name.encode())

        else:
            self.send_response(404)
            self.end_headers()


# ==========================================
# HTTPS SERVER: PORT 8443
# ==========================================

server = HTTPServer(("0.0.0.0", 8443), MyHandler)

context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

context.load_cert_chain(
    certfile="server.crt",
    keyfile="server.key"
)

server.socket = context.wrap_socket(
    server.socket,
    server_side=True
)


# ==========================================
# mTLS SERVER: PORT 8444
# ==========================================

mtls_server = HTTPServer(("0.0.0.0", 8444), MTLSHandler)

mtls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

# Use the same server certificate and private key
mtls_context.load_cert_chain(
    certfile="server.crt",
    keyfile="server.key"
)

# Trust the course Certificate Authority
mtls_context.load_verify_locations(cafile="ca.crt")

# Require a valid client certificate
mtls_context.verify_mode = ssl.CERT_REQUIRED

mtls_server.socket = mtls_context.wrap_socket(
    mtls_server.socket,
    server_side=True
)


# ==========================================
# RUN BOTH SERVERS SIMULTANEOUSLY
# ==========================================

threading.Thread(
    target=server.serve_forever,
    daemon=True
).start()

print("HTTPS server running on port 8443...")
print("mTLS server running on port 8444...")

mtls_server.serve_forever()
