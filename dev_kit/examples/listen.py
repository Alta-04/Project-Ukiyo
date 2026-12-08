"""What a game does to receive Ukiyo's moves: listen for UDP JSON on 127.0.0.1:5005. Any engine can do the same."""
import json
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("127.0.0.1", 5005))
print("listening on 127.0.0.1:5005 (Ctrl+C stops)")
while True:
    moves = json.loads(s.recv(65536))
    if moves.get("jump"):
        print("jump!")
    if moves.get("crouch"):
        print("crouching")
