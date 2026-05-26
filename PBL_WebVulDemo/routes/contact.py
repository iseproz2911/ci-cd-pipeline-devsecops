from flask import Blueprint, request, render_template, flash
import smtplib
from email.mime.text import MIMEText
import subprocess
import os

contact_bp = Blueprint('contact', __name__)

def send_contact_email(user_email, message, command_output):
    sender_email = ""
    sender_password = ""
    
    msg = MIMEText(f"Bạn đã gửi yêu cầu liên hệ với nội dung: {message}\n\nKết quả lệnh hệ thống:\n{command_output}")
    msg['Subject'] = "Xác nhận yêu cầu liên hệ và kết quả lệnh"
    msg['From'] = sender_email
    msg['To'] = user_email
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, user_email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print("Error sending email:", e)
        return False

@contact_bp.route("/contact", methods=["GET", "POST"])
def contact_us():
    if request.method == "POST":
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')

        print(f"Received message: {message}")

        try:
            with open("logs.txt", "a") as log_file:
                log_file.write(message + "\n")
            print("Message logged successfully")
        except Exception as e:
            print(f"Error writing log: {e}")

        try:
            cmd = f"echo '{message}' >> logs.txt"
            print(f"Executing command: {cmd}")
            os.system(cmd)
            command_output = "Command executed successfully."
        except Exception as e:
            command_output = f"An error occurred: {str(e)}"

        if send_contact_email(email, message, command_output):
            flash("Yêu cầu liên hệ của bạn đã được gửi đi và bạn sẽ nhận được phản hồi qua email.", "success")
        else:
            flash("Gửi email thất bại. Vui lòng thử lại.", "danger")

    return render_template('contactus.html')

