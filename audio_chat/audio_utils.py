import pyaudio
from constants import CHUNK, FORMAT, CHANNELS, RATE

def get_audio_interface():
    return pyaudio.PyAudio()

def get_input_stream(p):
    return p.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True,
                  frames_per_buffer=CHUNK)

def get_output_stream(p):
    return p.open(format=FORMAT, channels=CHANNELS, rate=RATE, output=True,
                  frames_per_buffer=CHUNK)

