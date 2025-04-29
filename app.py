from flask import Flask, request, send_file
import redis

app = Flask(__name__)

@app.route("/")
def index():
    return "Hello"

app.run(port=8880)