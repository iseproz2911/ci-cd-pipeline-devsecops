from flask import Blueprint, render_template, session

dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/dashboard")
def dashboard():
    print(f"Truy cập dashboard, session: {session}")
    return render_template("dashboard.html")
