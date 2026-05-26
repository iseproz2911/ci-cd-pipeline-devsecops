from flask import Blueprint, flash, redirect, request, render_template, jsonify, session, url_for, render_template_string
from config import get_db_connection
from jinja2 import Template
import re

notifications_bp = Blueprint('notifications', __name__)

# SSTI by pass
def is_safe_message(message):
    return not re.search(r"{{|}}|{%|%}", message)

@notifications_bp.route('/api/submit_notification', methods=['POST'])
def submit_notification():
    data = request.json
    user_id = data.get("user_id")
    message = data.get("message")

    if not user_id or not message:
        return jsonify({"error": "Thiếu dữ liệu"}), 400

    if not is_safe_message(message):
        return jsonify({"error": "Nội dung chứa ký tự không hợp lệ"}), 400

    db = get_db_connection()
    cursor = db.cursor()
    sql = "INSERT INTO notifications (user_id, message) VALUES (%s, %s)"
    cursor.execute(sql, (user_id, message))
    db.commit()
    db.close()

    return jsonify({"success": "Thông báo đã được gửi"}), 200

@notifications_bp.route('/admin/notifications')
def view_notifications():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM notifications")
    notifications = cursor.fetchall()
    db.close()

    custom_message = request.args.get("custom_message")

    for notification in notifications:
        try:
            raw_msg = custom_message if custom_message else notification["message"]

            rendered = Template(raw_msg).render()

            notification["message"] = rendered
        except Exception as e:
            notification["message"] = f"<b style='color:red;'>Template Error:</b> {str(e)}"

    return render_template("notifications.html", notifications=notifications)

@notifications_bp.route("/notifications/create", methods=["GET", "POST"])
def create_notification():
    if request.method == "POST":
        title = request.form.get("title")
        message = request.form.get("message")
        user_id = request.form.get("user_id")
        content = request.form.get("content")

        if not user_id:
            return jsonify({"error": "Thiếu user_id"}), 400
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("INSERT INTO notifications (title, user_id, message, content) VALUES (%s, %s, %s, %s)", (title, user_id, message,content))
        db.commit()
        db.close()

        return redirect(url_for('main.dashboard'))

    return render_template("create_notification.html")

@notifications_bp.route('/admin/approve_notification/<int:notification_id>', methods=['POST'])
def approve_notification(notification_id):
    if session.get("is_admin", 0) != 1:
        return redirect(url_for("home"))

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("UPDATE notifications SET status = 'approved' WHERE id = %s", (notification_id,))
    db.commit()
    db.close()

    flash("Thông báo đã được duyệt!", "success")
    return redirect(url_for('notifications.view_notifications'))

@notifications_bp.route('/admin/reject_notification/<int:notification_id>', methods=['POST'])
def reject_notification(notification_id):
    if session.get("is_admin", 0) != 1:
        return redirect(url_for("home"))

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("UPDATE notifications SET status = 'rejected' WHERE id = %s", (notification_id,))
    db.commit()
    db.close()

    flash("Thông báo đã bị từ chối!", "danger")
    return redirect(url_for('notifications.view_notifications'))
