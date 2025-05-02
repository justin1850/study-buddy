import socket
import threading
import pyaudio
from pynput import keyboard

# REMOTE_IP = '192.168.178.223' # Sid Windows IP
REMOTE_IP = '192.168.203.31' # Pierson IP 
SEND_PORT = 50007
RECEIVE_PORT = 50008

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100


p = pyaudio.PyAudio()

send_stream = p.open(format=FORMAT,
                     channels=CHANNELS,
                     rate=RATE,
                     input=True,
                     frames_per_buffer=CHUNK)

receive_stream = p.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        output=True,
                        frames_per_buffer=CHUNK)

send_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
receive_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
receive_socket.bind(("0.0.0.0", RECEIVE_PORT))


mute_send = False
mute_receive = False

def on_key_press(key):
    global mute_send, mute_receive
    try:
        if key.char == 'm':
            mute_send = not mute_send
            print(f"[Mic] {'Muted' if mute_send else 'Unmuted'}")
        elif key.char == 's':
            mute_receive = not mute_receive
            print(f"[Speaker] {'Muted' if mute_receive else 'Unmuted'}")
    except AttributeError:
        pass

keyboard_listener = keyboard.Listener(on_press=on_key_press)
keyboard_listener.start()



def transmit_audio():
    while True:
        if not mute_send:
            data = send_stream.read(CHUNK, exception_on_overflow=False)
            send_socket.sendto(data, (REMOTE_IP, SEND_PORT))

def receive_audio():
    while True:
        data, _ = receive_socket.recvfrom(CHUNK * 2)
        if not mute_receive:
            receive_stream.write(data)


print("Running two-way audio chat. Press 'm' to mute mic, 's' to mute speaker.")
send_thread = threading.Thread(target=transmit_audio, daemon=True)
receive_thread = threading.Thread(target=receive_audio, daemon=True)

send_thread.start()
receive_thread.start()

try:
    while True:
        pass  # Keep main thread alive
except KeyboardInterrupt:
    print("Exiting...")

# Cleanup handled automatically on interrupt.
