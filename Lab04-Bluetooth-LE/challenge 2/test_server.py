import socket

HOST = "0.0.0.0"
PORT = 9101

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(1)

print(f"Listening on {HOST}:{PORT}...")

while True:
    conn, addr = server.accept()
    print(f"Checker connected: {addr}")

    with conn:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            print("Received:", data.decode(errors="replace"))