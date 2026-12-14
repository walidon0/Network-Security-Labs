import socket

HOST = "10.8.0.62"
PORT = 9001

client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

client_socket.connect((HOST, PORT))

print("Connected to server!")

print("Before sending")

client_socket.sendall(b"PING\n")
print(client_socket.recv(1024).decode())

client_socket.sendall(b"ECHO Hello Walid\n")
print(client_socket.recv(1024).decode())

client_socket.sendall(b"SET country Algeria\n")
print(client_socket.recv(1024).decode())

client_socket.sendall(b"GET country\n")
print(client_socket.recv(1024).decode())

print("After sending")

response = client_socket.recv(1024)
print("Server replied:", response.decode())
