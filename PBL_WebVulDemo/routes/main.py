from flask import Blueprint, render_template, request, session
from config import get_db_connection

main_bp = Blueprint('main', __name__)

@main_bp.route("/")
def home():
    return render_template("home.html")

@main_bp.route("/dashboard")
def dashboard():
    print(f"Truy cập dashboard, session: {session}")
    return render_template("dashboard.html")