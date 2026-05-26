from flask import Blueprint, config, render_template, session, redirect, url_for, flash, request
import mysql.connector
from config import get_db_connection

admin_bp = Blueprint("admin", __name__)

@admin_bp.route("/admin/dashboard")
def admin_dashboard():
    if session.get("is_admin", 0) != 1:
        return redirect(url_for("home"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT id, username, email FROM users WHERE is_admin = 0")
    users = cursor.fetchall()

    cursor.execute("SELECT id, title, content FROM notifications ORDER BY id DESC")
    notifications = cursor.fetchall()

    db.close()

    return render_template("admin_dashboard.html", users=users, notifications=notifications)

@admin_bp.route("/admin/delete_user/<int:user_id>", methods=["POST"])
def delete_user(user_id):
    if "user_id" not in session or session.get("is_admin") != 1:
        flash("Bạn không có quyền truy cập!", "danger")
        return redirect(url_for("auth.login"))

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("DELETE FROM users WHERE id = %s AND is_admin = 0", (user_id,))
    db.commit()
    db.close()

    flash("Xóa user thành công!", "success")
    return redirect(url_for("admin.admin_dashboard"))
