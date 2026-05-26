#Vul

from flask import Flask, request, redirect, url_for, flash, session, send_from_directory, render_template, abort
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os
import random
import smtplib
from email.mime.text import MIMEText
import mysql.connector

app = Flask(__name__)
app.secret_key = '29112002'

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
MAX_CONTENT_LENGTH = 3 * 1024 * 1024 
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/upload", methods=["POST"])
def upload_file():
    if "avatar" not in request.files:
        return "No file part", 400

    file = request.files["avatar"]
    if file.filename == "":
        return "No selected file", 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)
        return "Upload successful", 200
    else:
        return "File not allowed", 400

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/forgot-password", methods=["POST"])
def forgot_password():
    email = request.form['email']
    otp = random.randint(100000, 999999)
    expiry = datetime.now() + timedelta(minutes=10)

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO otps (email, otp, expiry) VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE otp=%s, expiry=%s",
                   (email, otp, expiry, otp, expiry))
    conn.commit()
    cursor.close()
    conn.close()

    send_otp_email(email, otp)
    return "OTP sent", 200

MAX_ATTEMPTS = 5

@app.route("/reset-password", methods=["POST"])
def reset_password():
    email = request.form.get("email")
    otp = request.form.get("otp")
    new_password = request.form.get("new_password")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT otp, expiry FROM otps WHERE email = %s", (email,))
    result = cursor.fetchone()
    conn.commit()
    cursor.close()    

    if result:
        stored_otp, expiry = result
        if session.get(f"attempts_{email}", 0) >= MAX_ATTEMPTS:
            return "Too many incorrect attempts, please try again later", 429

        if int(stored_otp) == int(otp) and datetime.now() < expiry:
            session[f"attempts_{email}"] = 0
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET password = %s WHERE email = %s", (new_password, email))
            conn.commit()
            cursor.close()
            conn.close()
            return "Password reset successful", 200
        else:
            session[f"attempts_{email}"] = session.get(f"attempts_{email}", 0) + 1
            return "Invalid or expired OTP", 400
    else:
        return "OTP not found", 400


@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect(url_for("login"))

    user = session["user"]
    requested_user_id = request.args.get("user_id", default=user[0], type=int)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT username, email FROM users WHERE id = %s", (requested_user_id,))
    user_info = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user_info:
        return "User not found", 404

    return user_info 

# DB
def get_db_connection():
    return mysql.connector.connect(
        host="mysql-container",
        user="root",
        password="123456789",
        database="webvuldemo"
    )


def send_otp_email(email, otp):
    sender_email = "fake@gmail.com"
    sender_password = "fake-password"

    msg = MIMEText(f"Your OTP is: {otp}")
    msg['Subject'] = "Password Reset OTP"
    msg['From'] = sender_email
    msg['To'] = email

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print("Error sending email:", e)
        return False

@app.route("/vuln-sqli")
def vuln_sqli():
    user_id = request.args.get("id", "")
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = f"SELECT username, email FROM users WHERE id = {user_id}"
    
    try:
        cursor.execute(query)
        result = cursor.fetchone()
    except Exception as e:
        result = {"error": str(e)}
          
    cursor.close()
    conn.close()

    if result and isinstance(result, dict) and "error" not in result:
        return result
    elif isinstance(result, dict) and "error" in result:
        return result, 500
    else:
        return "No user found", 404

@app.route("/vuln-sqli-login")
def vuln_sqli_login():
    username = request.args.get("username", "")
    password = request.args.get("password", "")
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"

    try:
        cursor.execute(query)
        result = cursor.fetchone()
    except Exception as e:
        result = {"error": str(e)}

    cursor.close()
    conn.close()

    if result and isinstance(result, dict) and "error" not in result:
        return {"message": f"Welcome {result['username']}"}
    elif isinstance(result, dict) and "error" in result:
        return result, 500
    else:
        return {"message": "Login failed"}, 200


if __name__ == "__main__":
    app.run(debug=True,host='0.0.0.0', port=5000)
 
 

#Safe

# from flask import Flask, request, redirect, url_for, session, send_from_directory, jsonify, abort
# from werkzeug.utils import secure_filename
# from werkzeug.security import generate_password_hash, check_password_hash
# from datetime import datetime, timedelta
# import os
# import random
# import smtplib
# from email.mime.text import MIMEText
# import mysql.connector
# import re
# import secrets

# app = Flask(__name__)
# app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))

# UPLOAD_FOLDER = "uploads"
# ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
# app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
# app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024  # 3MB

# os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# def allowed_file(filename):
#     return (
#         '.' in filename and 
#         filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
#     )

# def is_strong_password(pw):
#     return (
#         len(pw) >= 8 and 
#         re.search(r'[A-Z]', pw) and 
#         re.search(r'[a-z]', pw) and 
#         re.search(r'[0-9]', pw)
#     )

# def is_valid_email(email):
#     return re.match(r"[^@]+@[^@]+\.[^@]+", email)

# def get_db_connection():
#     return mysql.connector.connect(
#         host=os.environ.get("DB_HOST", "mysql-container"),
#         user=os.environ.get("DB_USER", "root"),
#         password=os.environ.get("DB_PASSWORD", "123456789"),
#         database=os.environ.get("DB_NAME", "webvuldemo")
#     )

# def send_otp_email(to_email, otp):
#     sender_email = os.environ.get("SMTP_USER")
#     sender_password = os.environ.get("SMTP_PASS")
#     if not sender_email or not sender_password:
#         print("Missing SMTP credentials.")
#         return

#     msg = MIMEText(f"Your OTP is: {otp}")
#     msg['Subject'] = "Reset Password OTP"
#     msg['From'] = sender_email
#     msg['To'] = to_email

#     try:
#         server = smtplib.SMTP('smtp.gmail.com', 587)
#         server.starttls()
#         server.login(sender_email, sender_password)
#         server.sendmail(sender_email, to_email, msg.as_string())
#         server.quit()
#     except Exception as e:
#         print("Error sending email:", e)

# @app.route("/upload", methods=["POST"])
# def upload_file():
#     if "avatar" not in request.files:
#         return "No file part", 400

#     file = request.files["avatar"]
#     if file.filename == "":
#         return "No selected file", 400

#     if file and allowed_file(file.filename):
#         if file.content_type not in ['image/jpeg', 'image/png']:
#             return "Invalid content type", 400

#         filename = secrets.token_hex(8) + "_" + secure_filename(file.filename)
#         file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
#         file.save(file_path)
#         return "Upload successful", 200

#     return "Invalid file format", 400

# @app.route("/uploads/<filename>")
# def uploaded_file(filename):
#     if not allowed_file(filename):
#         abort(403)
#     return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

# @app.route("/login", methods=["POST"])
# def login():
#     username = request.form.get("username")
#     password = request.form.get("password")

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)
#     cursor.execute("SELECT id, username, password FROM users WHERE username = %s", (username,))
#     user = cursor.fetchone()
#     cursor.close()
#     conn.close()

#     if user and check_password_hash(user["password"], password):
#         session["user_id"] = user["id"]
#         return "Login successful", 200
#     return "Invalid credentials", 401

# @app.route("/logout")
# def logout():
#     session.pop("user_id", None)
#     return redirect(url_for("login"))

# @app.route("/forgot-password", methods=["POST"])
# def forgot_password():
#     email = request.form.get("email")
#     if not is_valid_email(email):
#         return "Invalid email format", 400

#     otp = random.randint(100000, 999999)
#     expiry = datetime.now() + timedelta(minutes=10)

#     conn = get_db_connection()
#     cursor = conn.cursor()
#     cursor.execute("""
#         INSERT INTO otps (email, otp, expiry)
#         VALUES (%s, %s, %s)
#         ON DUPLICATE KEY UPDATE otp=%s, expiry=%s
#     """, (email, otp, expiry, otp, expiry))
#     conn.commit()
#     cursor.close()
#     conn.close()

#     send_otp_email(email, otp)
#     return "OTP sent", 200

# MAX_ATTEMPTS = 5

# @app.route("/reset-password", methods=["POST"])
# def reset_password():
#     email = request.form.get("email")
#     otp = request.form.get("otp")
#     new_password = request.form.get("new_password")

#     if not is_valid_email(email) or not is_strong_password(new_password):
#         return "Invalid input", 400

#     session_key = f"attempts_{email}"
#     attempts = session.get(session_key, 0)

#     if attempts >= MAX_ATTEMPTS:
#         return "Too many attempts", 429

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)
#     cursor.execute("SELECT otp, expiry FROM otps WHERE email = %s", (email,))
#     record = cursor.fetchone()

#     if not record:
#         return "OTP not found", 400

#     if datetime.now() > record["expiry"] or str(record["otp"]) != str(otp):
#         session[session_key] = attempts + 1
#         return "Invalid or expired OTP", 400

#     hashed_password = generate_password_hash(new_password)
#     cursor.execute("UPDATE users SET password = %s WHERE email = %s", (hashed_password, email))
#     conn.commit()
#     cursor.close()
#     conn.close()

#     session[session_key] = 0
#     return "Password reset successful", 200

# @app.route("/profile", methods=["GET"])
# def profile():
#     user_id = session.get("user_id")
#     if not user_id:
#         return redirect(url_for("login"))

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)
#     cursor.execute("SELECT username, email FROM users WHERE id = %s", (user_id,))
#     user = cursor.fetchone()
#     cursor.close()
#     conn.close()

#     if not user:
#         return "User not found", 404

#     return jsonify(user)

# @app.route("/vuln-sqli")
# def vuln_sqli():
#     user_id = request.args.get("id", "")
    
#     if not user_id.isdigit():
#         return {"error": "Invalid input"}, 400

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)
    
#     cursor.execute("SELECT username, email FROM users WHERE id = %s", (user_id,))
#     result = cursor.fetchone()

#     cursor.close()
#     conn.close()

#     if result:
#         return result
#     else:
#         return "No user found", 404


# if __name__ == "__main__":
#     app.run(debug=False, host="0.0.0.0", port=5000)

