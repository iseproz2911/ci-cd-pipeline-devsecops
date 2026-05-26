from flask import Blueprint, redirect, request, jsonify, session, url_for
import mysql.connector
from config import get_db_connection

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    email = data.get("email")

    conn = get_db_connection()
    cursor = conn.cursor()

    query = f"INSERT INTO users (username, password, email) VALUES ('{username}', '{password}', '{email}')"
    try:
        cursor.execute(query)
        conn.commit()
        return jsonify({"message": "Đăng ký thành công!"}), 201
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        cursor.close()
        conn.close()

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        query = f"SELECT id, username, email, avatar, is_admin FROM users WHERE username = '{username}' AND password = '{password}'"
        cursor.execute(query)
        user = cursor.fetchone()
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        try:
            cursor.close()
        except:
            pass
        conn.close()

    if user:
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["email"] = user["email"]
        session["avatar"] = user["avatar"] if user["avatar"] else "default.jpg"
        session["is_admin"] = user["is_admin"]

        if user["is_admin"] == '1':
            return redirect(url_for('admin.admin_dashboard'))
        return redirect(url_for('home'))
    else:
        return jsonify({"error": "Sai tài khoản hoặc mật khẩu"}), 401

# @auth_bp.route("/login", methods=["POST"])
# def login():
#     data = request.json
#     username = data.get("username")
#     password = data.get("password")

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)

#     # cursor.execute("SELECT id, username, email, avatar, is_admin FROM users WHERE username = %s AND password = %s", (username, password))
#     # user = cursor.fetchone()

#     query = f"SELECT id, username, email, avatar, is_admin FROM users WHERE username = '{username}' AND password = '{password}'"
#     cursor.execute(query)
#     user = cursor.fetchone()

#     cursor.close()
#     conn.close()

#     if user:
#         session["user_id"] = user["id"]
#         session["username"] = user["username"]
#         session["email"] = user["email"]
#         session["avatar"] = user["avatar"] if user["avatar"] else "default.jpg"

#         session["is_admin"] = user[5]

#         print(f"User is_admin session value: {session.get('is_admin')}")
#         is_admin = user[5] 
#         if is_admin == '1':
#             return redirect(url_for('admin.admin_dashboard'))
#         return redirect(url_for('home'))
#     else:
#         return jsonify({"error": "Sai tài khoản hoặc mật khẩu"}), 401
