from flask import Blueprint, render_template, request, jsonify, flash
import os
import json
import pickle

settings_bp = Blueprint("settings", __name__)

UPLOAD_FOLDER = "uploadsjson"
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

SETTINGS_FILE = os.path.join(UPLOAD_FOLDER, "settings.json")
PICKLE_FILE = os.path.join(UPLOAD_FOLDER, "settings.pickle")

@settings_bp.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        data = request.form.get("json_data")
        if data:
            try:
                json_data = json.loads(data)
                with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, indent=4)
                flash("Lưu JSON thành công!", "success")
            except json.JSONDecodeError:
                flash("Dữ liệu JSON không hợp lệ!", "danger")

        return render_template("settings.html")

    json_data = {}
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            json_data = json.load(f)

    return render_template("settings.html", json_data=json.dumps(json_data, indent=4))

@settings_bp.route("/settings/pickle", methods=["POST"])
def save_pickle():
    file = request.files.get("pickle_file")
    if file:
        file.save(PICKLE_FILE)
        flash("Lưu Pickle thành công!", "success")
    return render_template("settings.html")

@settings_bp.route("/settings/unpickle", methods=["POST"])
def load_pickle():
    file = request.files.get("pickle_file")
    if file:
        data = file.read()
        try:
            obj = pickle.loads(data)
            print("DEBUG: Đã giải nén xong!")
        except pickle.UnpicklingError:
            print("DEBUG: File Pickle bị lỗi!")
        except Exception as e:
            print(f"DEBUG: Lỗi khác: {e}")
    return "Xem log terminal!"
