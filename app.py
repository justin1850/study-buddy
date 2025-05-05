import eventlet
eventlet.monkey_patch()
from flask import Flask, jsonify, Response, request, send_file, redirect, render_template, make_response, url_for
from werkzeug.utils import secure_filename
from flask_socketio import SocketIO, join_room, leave_room, emit
import os
import redis
import uuid

import database

UPLOAD_FOLDER = 'static/avatars/'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif'}

database.connect()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
socketio = SocketIO(app)

R_Server = redis.StrictRedis()
try:
    R_Server.ping()
except:
    print("REDIS: Not Running -- No Streams Available")
    R_Server = None

# Redis functions
def start_session(uuid, name):
    # store profile to uuid
    R_Server.set(uuid, name)

def stop_session(uuid):
    R_Server.delete(uuid)

def get_session(uuid):
    res = R_Server.get(uuid)
    res = res.decode('utf-8')
    return res

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    return "Hello"

@app.route("/login", methods=["GET", "POST"])
def loginPage():
    if request.method == "GET":
        return render_template('login.j2')

    fields = ['username', 'password', 'mode']
    for field in fields:
        if field not in request.form:
            return "ERROR"
        if len(str(request.form.get(field)).strip()) == 0:
            return "ERROR"
    
    if request.form.get('mode') not in ['login', 'register']:
        return "ERROR"
    
    username = request.form.get('username')
    password = request.form.get('password')
    mode = request.form.get('mode')

    if mode == 'register':
        if( database.register_user(username, password) == False):
            print("ACCOUNT ALREADY EXISTS, USERNAME MUST BE UNIQUE")
            return redirect("/login")
        else:
            userID = str(uuid.uuid4())
            print(userID)
            resp = make_response(redirect(f'/profile/{username}'))
            resp.set_cookie('userid', userID)
            start_session(userID, username)
            print("SUCCESSFULLY REGISTERED USER")
            return resp
    elif mode == 'login':
        if( database.auth_user(username, password) == True):
            # create uuid
            userID = str(uuid.uuid4())
            print(userID)
            
            # add uuid --> profile to Redis
            start_session(userID, username)

            # set cookie
            resp = make_response(redirect(f'/profile/{username}'))
            resp.set_cookie('userid', userID)
            print("SUCCESSFULLY AUTHENTICATED USER")
            return resp
        else:
            print("INCORRECT USERNAME OR PASSWORD")
            return redirect('/login')


    print(request.form.get('username'))
    print(request.form.get('password'))
    print('MODE:', str(request.form.get('mode')).upper())
    return redirect('/games/minesweeper')

@app.route("/profile", methods=['GET'])
def allProfiles():
    return database.get_all_profile()

@app.route("/profile/<user>", methods=['GET', 'POST', 'PUT', 'DELETE'])
def changeProfile(user):
    id = request.cookies.get("userid")
    print(f"id: {id}")
    if id == None:
        return redirect('/login')

    if request.method == "GET":
        profile = database.get_profile(user)
        # checking if user is accessing own profile
        if user == get_session(id):
            return render_template("profile.j2", profile=profile, readonly=False)
        else:
            return render_template("profile.j2", profile=profile, readonly=True)
        
    if request.method == "POST" or request.method == "PUT":
        avatar_file = request.files.get('avatar')

        fname = request.form.get('fname')
        lname = request.form.get('lname')

        if(fname != None):
            database.update_profile(user, fname, "fname")
        if(lname != None):
            database.update_profile(user, lname, "lname")
        if(avatar_file != None):
            if avatar_file.filename == '':
                print('No selected file')
                return redirect(f"profile/{user}")
            # save file
            if allowed_file(avatar_file.filename):
                filename = secure_filename(avatar_file.filename)
                avatar_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                print("passed")
                # return redirect(url_for('download_file', name=filename))
                # Update database
                database.update_profile(user, f"/static/avatars/{filename}", "avatar_file")
            else:
                return "UNABLE TO READ FILE TYPE"
    
        profile = database.get_profile(user)

        return render_template("profile.j2", profile=profile, readonly=False)
    
    if request.method == "DELETE":
        id = request.cookies.get("userid")
        if id == None:
            print("NOT LOGGED IN CORRECTLY")
        else:
            database.delete_user(user)
        
        return redirect('/login')


@app.route("/logout", methods=['POST'])
def logout():
    # remove user from redis database (remove from session)
    id = request.cookies.get("userid")
    stop_session(id)
    
    # invalidate cookie
    response = make_response(redirect('/login'))
    response.set_cookie('userid', "", expires=0)

    return response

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
    emit('message', {'user': 'System', 'text': f"{username} left the chat."}, room=room)

socketio.run(app, port=8000, debug=True)

