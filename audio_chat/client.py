import socket
import threading
from constants import CHUNK, PORT
from audio_utils import get_audio_interface, get_input_stream, get_output_stream
from pynput import keyboard

mute = False

def toggle_mute():
    global mute
    mute = not mute
    print("[CLIENT] Muted" if mute else "[CLIENT] Unmuted")

def on_press(key):
    if key.char == 'm':
        toggle_mute()

listener = keyboard.Listener(on_press=on_press)
listener.start()

p = get_audio_interface()
stream_out = get_output_stream(p)

s = socket.socket()
s.connect(("192.168.201.119", PORT))  # Replace <SERVER_IP> with server's IP


def receive_audio():
    while True:
        try:
            data = s.recv(CHUNK * 2)
            if data:
                stream_out.write(data)
        except:
            break

threading.Thread(target=receive_audio).start()

stream_in = get_input_stream(p)

while True:
    try:
        if not mute:
            data = stream_in.read(CHUNK)
            s.sendall(data)
    except:
        break
