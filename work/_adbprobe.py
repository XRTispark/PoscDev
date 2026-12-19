import socket, struct
s = socket.create_connection(("127.0.0.1", 15038), timeout=5)
s.sendall(b"000chost:version")
try:
    print("resp:", s.recv(4096))
except Exception as e:
    print("err", e)
s.close()
