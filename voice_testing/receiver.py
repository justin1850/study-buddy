# receiver.py
import socket
import pyaudio

# Audio stream setup
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

# Set up UDP socket
IP = "0.0.0.0"
PORT = 50007
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((IP, PORT))

# Start PyAudio stream
audio = pyaudio.PyAudio()
stream = audio.open(format=FORMAT, channels=CHANNELS, rate=RATE, output=True, frames_per_buffer=CHUNK)

print("Listening for audio...")

while True:
    try:
        data, addr = sock.recvfrom(2048)
        stream.write(data)
    except KeyboardInterrupt:
        print("\nStopping...")
        break

stream.stop_stream()
stream.close()
audio.terminate()
sock.close()
