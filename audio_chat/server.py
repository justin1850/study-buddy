import socket
import threading
from constants import CHUNK, PORT

clients = []

def handle_client(conn):
    while True:
        try:
            data = conn.recv(CHUNK * 2)
            if not data:
                break
            for client in clients:
                if client != conn:
                    client.sendall(data)
        except:
            break
    conn.close()
    clients.remove(conn)

s = socket.socket()
s.bind(("", PORT))
s.listen(5)
print(f"[SERVER] Listening on port {PORT}")

while True:
    conn, addr = s.accept()
    print(f"[SERVER] Connected by {addr}")
    clients.append(conn)
    threading.Thread(target=handle_client, args=(conn,)).start()

