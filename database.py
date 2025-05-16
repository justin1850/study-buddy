import sqlite3
import os
import hashlib

__db = None

def connect():
    global __db

    __db = sqlite3.connect("users.db")
    cursor = __db.cursor()

    # delete file to empty tables
    # cursor.execute("DROP TABLE users")
    # cursor.execute("DROP TABLE profiles")

    table_users = "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, password TEXT, salt TEXT)"
    table_profiles = "CREATE TABLE IF NOT EXISTS profiles (userid INTEGER, fname TEXT, lname TEXT, avatar_file TEXT)"

    cursor.execute(table_users)
    cursor.execute(table_profiles)

    __db.close()
    # cursor.close()

def register_user(username:str, password: str) -> bool:
    __db = sqlite3.connect('users.db')
    cursor = __db.cursor()

    cursor.execute(f"SELECT id FROM users WHERE username = '{username}'")
    id =  cursor.fetchone()
    if id != None:
        return False

    # create salt
    salt = os.urandom(10).decode('utf-8', errors='ignore')

    # put salt on password
    password += salt

    hash = hashlib.sha256()
    hash.update(password.encode())
    hash = hash.hexdigest()

    # put username, password, salt in database
    register_sql = "INSERT INTO users (username, password, salt) VALUES(?, ?, ?)"
    cursor.execute(register_sql, (username, hash, salt))
    __db.commit()

    cursor.execute(f"SELECT id FROM users WHERE username = '{username}'")
    id = cursor.fetchone()
    cursor.execute(f"INSERT INTO profiles (userid, fname, lname, avatar_file) VALUES ({id[0]},'unknownFirstName','unknownLastName', '/static/avatars/avatar.png')")
    __db.commit()
    cursor.close()
    __db.close()
    return True

def auth_user(username, password):
    __db = sqlite3.connect('users.db')
    cursor = __db.cursor()
    cursor.execute(f"SELECT password, salt FROM users WHERE username = '{username}'")
    auth = cursor.fetchone()
    print(auth)
    cursor.close()
    __db.close()

    if auth == None:
        return False

    hash = password + auth[1]

    s256 = hashlib.sha256()
    # s256.update(auth[1].encode())
    # s256.update(password.encode())
    s256.update(hash.encode())
    hashword = s256.hexdigest()

    print(hashword)

    if auth[0] == hashword:
        return True
    return False

def get_profile(username):
    __db = sqlite3.connect('users.db')
    cursor = __db.cursor()

    print("All users:")
    c = cursor.execute('SELECT * FROM users')
    rows = c.fetchall()
    for row in rows:
        print("\t\t".join(str(cell) for cell in row))

    cursor.execute(f"SELECT id FROM users WHERE username= '{username}'")
    id = cursor.fetchone()

    profile_sql = f"SELECT fname FROM profiles WHERE userid={id[0]}"
    cursor.execute(profile_sql)
    fname = cursor.fetchone()

    profile_sql = f"SELECT lname FROM profiles WHERE userid={id[0]}"
    cursor.execute(profile_sql)
    lname = cursor.fetchone()

    profile_sql = f"SELECT avatar_file FROM profiles WHERE userid={id[0]}"
    cursor.execute(profile_sql)
    avatar_file = cursor.fetchone()

    profile = {
        'username' : username,
        'fname' : fname,
        'lname' : lname,
        'avatar_file' : avatar_file
    }

    cursor.close()
    __db.close()

    return profile

def update_profile(username, value, column):
    __db = sqlite3.connect('users.db')
    cursor = __db.cursor()
    cursor.execute(f"SELECT id FROM users WHERE username = '{username}'")
    id = cursor.fetchone()
    cursor.execute(f"UPDATE profiles SET {column} = '{value}' WHERE userid = {id[0]}")

    print("All profiles:")
    c = cursor.execute('SELECT * FROM profiles')
    rows = c.fetchall()
    for row in rows:
        print("\t\t".join(str(cell) for cell in row))
    
    __db.commit()
    cursor.close()
    __db.close()

def get_all_profile():
    __db = sqlite3.connect('users.db')
    cursor = __db.cursor()
    c = cursor.execute('SELECT username FROM users')
    all = c.fetchall()
    print(all)
    
    return all

def delete_user(user):
    __db = sqlite3.connect('users.db')
    cursor = __db.cursor()
    cursor.execute(f"SELECT id FROM users WHERE username = '{user}'")
    id = cursor.fetchone()
    cursor.execute(f"DELETE FROM profiles WHERE userid = {id[0]}")
    cursor.execute(f"DELETE FROM users WHERE username = {user}")

    __db.commit()
    cursor.close()