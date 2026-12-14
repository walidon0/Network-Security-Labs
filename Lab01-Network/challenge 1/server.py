import socket
import threading

HOST = "10.8.0.62"
PORT = 9001

storage = {}
storage_lock = threading.Lock()

storage["name"] = "walid"
storage["age"] = "21"
storage["city"] = "Cagliari"

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

server_socket.bind((HOST, PORT))
server_socket.listen()

print("Server is listening...")

def handle_client(client_socket):
    buffer = ""

    while True:
        data = client_socket.recv(1024)

        if data == b"":
            break

        buffer += data.decode()
        while "\n" in buffer:
            message, buffer = buffer.split("\n", 1)
            print("Received:", message)

            if message == "PING":
                client_socket.sendall(b"PONG\n")

            elif message.startswith("ECHO "):
                text = message[5:]
                client_socket.sendall(text.encode() + b"\n")

            elif message.startswith("SET "):
                parts = message.split(maxsplit=2)

                if len(parts) < 3:
                    client_socket.sendall(b"ERR\n")
                else:    
                    key = parts[1]
                    value = parts[2]

                    with storage_lock:
                        storage[key] = value

                    client_socket.sendall(b"OK\n")

            elif message.startswith("GET "):
                parts = message.split()
                if len(parts) < 2:
                     client_socket.sendall(b"ERR\n")
                else:
                    key = parts[1]

                    with storage_lock:
                         value = storage.get(key)

                    if value is not None:
                        client_socket.sendall(value.encode() + b"\n")
                    else:
                        client_socket.sendall(b"NOT_FOUND\n")
            else:
                client_socket.sendall(b"ERR\n")        

while True:
    client_socket, client_address = server_socket.accept()
    print("Connected by:", client_address)

    client_thread = threading.Thread(
        target=handle_client,
        args=(client_socket,)
    )

    client_thread.start()

    

    
