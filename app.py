import eventlet
eventlet.monkey_patch()

from flask import Flask, jsonify, Response, request, send_from_directory, redirect, render_template, make_response, url_for, session
from werkzeug.utils import secure_filename
from flask_socketio import SocketIO, join_room, leave_room, emit
import os
import redis
import uuid
import time
import shutil

import database

UPLOAD_FOLDER = 'static/uploads/'
AVATAR_FOLDER = 'static/avatars/'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif'}

database.connect()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['AVATAR_FOLDER'] = AVATAR_FOLDER
socketio = SocketIO(app)

R_Server = redis.StrictRedis()
try:
    R_Server.ping()
except:
    print("REDIS: Not Running -- No Streams Available")
    R_Server = None

ROOM_KEY = "chat:rooms"

def start_session(uuid, name):
    R_Server.set(uuid, name)

def stop_session(uuid):
    R_Server.delete(uuid)

def get_session(uuid):
    res = R_Server.get(uuid)
    res = res.decode('utf-8')
    return res

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def add_room(name):
    if R_Server:
        R_Server.sadd(ROOM_KEY, name)

def get_rooms():
    if R_Server:
        rooms = R_Server.smembers(ROOM_KEY)
        return sorted([room.decode("utf-8") for room in rooms])
    return []

def cleanup_rooms():
    while True:
        if R_Server:
            user_keys = R_Server.keys("room:users:*")
            for key in user_keys:
                if R_Server.ttl(key) == -2:
                    room_name = key.decode().split(":")[-1]
                    R_Server.srem(ROOM_KEY, room_name)
                    room_dir = os.path.join(app.config['UPLOAD_FOLDER'], room_name)
                    if os.path.isdir(room_dir):
                        shutil.rmtree(room_dir)
                        print(f"Cleaned up expired room: {room_name}")
        time.sleep(60)

eventlet.spawn(cleanup_rooms)

@app.route("/")
def index():
    return redirect('/login')

@app.route("/login", methods=["GET", "POST"])
def loginPage():
    if request.method == "GET":
        return render_template('login.j2')

    fields = ['username', 'password', 'mode']
    for field in fields:
        if field not in request.form or not request.form.get(field).strip():
            return "ERROR"

    username = request.form.get('username')
    password = request.form.get('password')
    mode = request.form.get('mode')

    if mode not in ['login', 'register']:
        return "ERROR"

    if mode == 'register':
        if not database.register_user(username, password):
            print("ACCOUNT ALREADY EXISTS, USERNAME MUST BE UNIQUE")
            return redirect("/login")
        userID = str(uuid.uuid4())
        resp = make_response(redirect(f'/profile/{username}'))
        resp.set_cookie('userid', userID)
        start_session(userID, username)
        return resp
    else:
        if database.auth_user(username, password):
            userID = str(uuid.uuid4())
            start_session(userID, username)
            resp = make_response(redirect(f'/profile/{username}'))
            resp.set_cookie('userid', userID)
            return resp
        else:
            return redirect('/login')

@app.route("/profile/<user>", methods=['GET', 'POST', 'PUT', 'DELETE'])
def changeProfile(user):
    id = request.cookies.get("userid")
    if id is None:
        return redirect('/login')

    if request.method == "GET":
        profile = database.get_profile(user)
        readonly = user != get_session(id)
        return render_template("profile.j2", profile=profile, readonly=readonly)

    if request.method in ["POST", "PUT"]:
        avatar_file = request.files.get('avatar')
        fname = request.form.get('fname')
        lname = request.form.get('lname')

        if fname:
            database.update_profile(user, fname, "fname")
        if lname:
            database.update_profile(user, lname, "lname")
        if avatar_file and avatar_file.filename and allowed_file(avatar_file.filename):
            filename = secure_filename(avatar_file.filename)
            avatar_file.save(os.path.join(app.config['AVATAR_FOLDER'], filename))
            database.update_profile(user, f"/static/avatars/{filename}", "avatar_file")

        profile = database.get_profile(user)
        return render_template("profile.j2", profile=profile, readonly=False)

    if request.method == "DELETE":
        database.delete_user(user)
        return redirect('/login')

@app.route("/logout", methods=['POST'])
def logout():
    id = request.cookies.get("userid")
    stop_session(id)
    response = make_response(redirect('/login'))
    response.set_cookie('userid', "", expires=0)
    return response

@app.route("/rooms", methods=["GET", "POST"])
def room_lobby():
    id = request.cookies.get("userid")
    if not id or not get_session(id):
        return redirect("/login")
    
    profile = database.get_profile(get_session(id))

    if request.method == "POST":
        room_name = request.form.get("room_name").strip()
        if room_name:
            add_room(room_name)
            return redirect(url_for("room", profile=profile, room_id=room_name))

    rooms = get_rooms()
    return render_template("rooms.j2", profile=profile, rooms=rooms)

@app.route("/room/<room_id>")
def room(room_id):
    id = request.cookies.get("userid")
    if not id or not get_session(id):
        return redirect("/login")
    
    profile = database.get_profile(get_session(id))
    rooms = get_rooms()

    return render_template("chat_room.j2", profile=profile, rooms=rooms, room_id=room_id, user_id=id)

@app.route("/upload/<room_id>", methods=["POST"])
def upload_file(room_id):
    id = request.cookies.get("userid")
    if not id or not get_session(id):
        return jsonify({"error": "Not logged in"}), 403

    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        room_folder = os.path.join(app.config['UPLOAD_FOLDER'], room_id)
        os.makedirs(room_folder, exist_ok=True)
        path = os.path.join(room_folder, filename)
        file.save(path)

        file_url = f"/static/uploads/{room_id}/{filename}"
        return jsonify({"message": "File uploaded", "url": file_url})

    return jsonify({"error": "File type not allowed"}), 400

@app.route("/chat", methods=["GET", "POST"])
def chat():
    id = request.cookies.get("userid")
    if not id or not get_session(id):
        return redirect("/login")
    return render_template('chat.j2')

@socketio.on('join')
def join_chat(data):
    username = get_session(data['userid'])
    room = data['room']
    join_room(room)
    R_Server.sadd(f"room:users:{room}", data['userid'])
    R_Server.persist(f"room:users:{room}")
    emit('message', {'user': 'system',  'text': f"{username} joined the chat."}, room=room)

@socketio.on('message')
def send_chat(data):
    username = get_session(data['userid'])
    room = data['room']
    text = data['text']
    emit('message', {'user': username, 'text': text}, room=room)

@socketio.on('leave')
def handle_leave(data):
    username = get_session(data['userid'])
    room = data['room']
    leave_room(room)
    R_Server.srem(f"room:users:{room}", data['userid'])
    if R_Server.scard(f"room:users:{room}") == 0:
        R_Server.srem(ROOM_KEY, room)
        R_Server.delete(f"room:users:{room}")
        room_dir = os.path.join(app.config['UPLOAD_FOLDER'], room)
        if os.path.isdir(room_dir):
            shutil.rmtree(room_dir)
            print(f"Deleted room instantly: {room}")
    emit('message', {'user': 'System', 'text': f"{username} left the chat."}, room=room)

@socketio.on("file")
def file_uploaded(data):
    username = get_session(data['userid'])
    emit("file", {
        "user": username,
        "filename": data["filename"],
        "url": data["url"]
    }, room=data["room"])

@socketio.on('voice-offer')
def handle_voice_offer(data):
    room = data['room']
    emit('voice-offer', data, room=room, include_self=False)

@socketio.on('voice-answer')
def handle_voice_answer(data):
    room = data['room']
    emit('voice-answer', data, room=room, include_self=False)

@socketio.on('new-ice-candidate')
def handle_new_ice_candidate(data):
    room = data['room']
    emit('new-ice-candidate', data, room=room, include_self=False)

@socketio.on('voice')
def handle_voice(data):
    emit('voice', data, room=data['room'], include_self=False)

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=8000, debug=True)
