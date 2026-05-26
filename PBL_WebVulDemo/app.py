from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_from_directory, send_file, abort
import mysql.connector
import smtplib
import os
import random
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from config import get_db_connection
from werkzeug.utils import secure_filename
from routes.settings import settings_bp
from routes.admin import admin_bp
from routes.notifications import notifications_bp
from routes.contact import contact_bp 
from routes.ssrf import ssrf_bp
from routes.main import main_bp
from routes.products import products_bp
from routes.card import card_bp
from routes.logging import log_injection_bp

app = Flask(__name__)
app.secret_key = ''

app.register_blueprint(admin_bp, url_prefix="/admin")

app.register_blueprint(notifications_bp)

app.register_blueprint(contact_bp)

app.register_blueprint(ssrf_bp)

app.register_blueprint(main_bp)

app.register_blueprint(products_bp)

app.register_blueprint(card_bp)

app.register_blueprint(log_injection_bp)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

UPLOAD_JSON_FOLDER = "uploadsjson"
app.config["UPLOAD_JSON_FOLDER"] = UPLOAD_JSON_FOLDER
app.register_blueprint(settings_bp)

for folder in [UPLOAD_FOLDER, UPLOAD_JSON_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

def is_safe_path(base_dir, path):
    abs_base = os.path.abspath(base_dir)
    abs_path = os.path.abspath(os.path.join(base_dir, path))

    return abs_path.startswith(abs_base)

@app.route("/uploads/")
def get_uploaded_file():
    filename = request.args.get("file", "default.jpg")
    if not filename:
        abort(400, "Thiếu tham số file!")

    file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    if os.path.exists(file_path):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    abort(404, "Không tìm thấy file!")

#IDOR
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user = session["user"]
    requested_user_id = request.args.get('user_id', default=user[0], type=int)

    print(f"[DEBUG] Requested user_id: {requested_user_id}, Session user_id: {user[0]}") # Debug

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT username, email, avatar FROM users WHERE id = %s", (requested_user_id,))
    user_info = cursor.fetchone()
    print(f"[DEBUG] User Info: {user_info}")
    cursor.close()
    conn.close()

    if not user_info:
        return "User not found", 404

    return render_template("profile.html", user=user_info)

@app.route("/update-profile", methods=["POST"])
def update_profile():
    if "user" not in session:
        return redirect(url_for("login"))

    user = session["user"]
    user_id = user[0] 
    username = request.form.get("username")
    email = request.form.get("email")

    avatar_filename = session.get("avatar", "default.jpg")

    if "avatar" in request.files:
        avatar = request.files["avatar"]
        if avatar.filename != "":
            ext = avatar.filename.rsplit(".", 1)[-1].lower()
            if ext in ALLOWED_EXTENSIONS:
                avatar_filename = f"{user_id}_{secure_filename(avatar.filename)}"
                avatar_path = os.path.join(app.config['UPLOAD_FOLDER'], avatar_filename)
                avatar.save(avatar_path)
            else:
                flash("Định dạng file không hợp lệ! Chỉ chấp nhận jpg, jpeg, png.", "danger")
                return redirect(url_for("profile"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET username = %s, email = %s, avatar = %s WHERE id = %s", 
                   (username, email, avatar_filename, user_id))
    conn.commit()
    cursor.close()
    conn.close()

    session["user"] = (user_id, username, email, avatar_filename)
    session["username"] = username
    session["email"] = email
    session["avatar"] = avatar_filename

    flash("Cập nhật hồ sơ thành công!", "success")
    return redirect(url_for("profile"))

@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("Bạn đã đăng xuất thành công!", "success")
    return redirect(url_for("login"))

@app.route('/admin/notifications')
def notifications():
    return "Trang thông báo"

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        email = request.form["email"]

        conn = get_db_connection()
        cursor = conn.cursor()
        query = f"INSERT INTO users (username, password, email) VALUES ('{username}', '{password}', '{email}')"
        cursor.execute(query)
        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")

# @app.route("/login", methods=["GET", "POST"])
# def login():
#     show_forgot = False
#     session.pop('_flashes', None)
#     if request.method == "POST":
#         username = request.form["username"]
#         password = request.form["password"]
#         conn = get_db_connection()
#         cursor = conn.cursor()
#         query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
#         cursor.execute(query)
#         user = cursor.fetchone()
#         cursor.close()
#         conn.close()

#         if user:
#             session["user"] = user
#             session["is_admin"] = int(user[5])

#             if session["is_admin"] == 1:
#                 return redirect(url_for("admin.admin_dashboard"))
#             return redirect(url_for("main.home"))
#         else:
#             flash("Sai tài khoản hoặc mật khẩu!", "danger")
#             show_forgot = True

#     return render_template("login.html", show_forgot=show_forgot)

@app.route("/login", methods=["GET", "POST"])
def login():
    show_forgot = False
    session.pop('_flashes', None)

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
            cursor.execute(query)
            user = cursor.fetchone()
        except Exception as e:
            flash(f"Lỗi SQL: {e}", "danger")
            return render_template("login.html", show_forgot=True)
        finally:
            try:
                cursor.close()
            except:
                pass
            conn.close()

        if user:
            session["user"] = user
            session["is_admin"] = int(user[5])

            if session["is_admin"] == 1:
                return redirect(url_for("admin.admin_dashboard"))
            return redirect(url_for("main.home"))
        else:
            flash("Sai tài khoản hoặc mật khẩu!", "danger")
            show_forgot = True

    return render_template("login.html", show_forgot=show_forgot)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form['email']
        otp = random.randint(100000, 999999)
        expiry = datetime.now() + timedelta(minutes=10)

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO otps (email, otp, expiry) VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE otp=%s, expiry=%s", (email, otp, expiry, otp, expiry))
        conn.commit()
        cursor.close()
        conn.close()

        if send_otp_email(email, otp):
            flash("OTP đã được gửi vào email của bạn.", "success")
            return redirect(url_for("reset_password"))
        else:
            flash("Không thể gửi OTP. Vui lòng thử lại!", "danger")

    return render_template("forgot_password.html")

@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        email = request.form.get("email")
        otp = request.form.get("otp")
        new_password = request.form.get("new_password")

        if not email or not otp or not new_password:
            flash("Vui lòng nhập đầy đủ thông tin!", "danger")
            return redirect(url_for("reset_password"))

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT otp, expiry FROM otps WHERE email = %s", (email,))
        result = cursor.fetchone()

        if result and int(result[0]) == int(otp) and datetime.now() < result[1]:
            cursor.execute("UPDATE users SET password = %s WHERE email = %s", (new_password, email))
            conn.commit()
            flash("Mật khẩu đã được đặt lại thành công!", "success")
            return redirect(url_for("login"))
        else:
            flash("OTP không hợp lệ hoặc đã hết hạn!", "danger")

    return render_template("reset_password.html")

def send_otp_email(email, otp):
    sender_email = ""
    sender_password = "jdyz vith gnpq sbti"
    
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

if __name__ == "__main__":
    app.run(debug=False)
