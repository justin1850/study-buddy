# transmitter.py
import socket
import pyaudio

# Audio stream setup
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

# Destination IP and port
RECEIVER_IP = "REPLACE_WITH_WINDOWS_IP"
PORT = 50007

# Create socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Start PyAudio stream
audio = pyaudio.PyAudio()
stream = audio.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)

print(f"Streaming to {RECEIVER_IP}:{PORT}...")

while True:
    try:
        data = stream.read(CHUNK)
        sock.sendto(data, (RECEIVER_IP, PORT))
    except KeyboardInterrupt:
        print("\nStopping...")
        break

stream.stop_stream()
stream.close()
audio.terminate()
sock.close()
