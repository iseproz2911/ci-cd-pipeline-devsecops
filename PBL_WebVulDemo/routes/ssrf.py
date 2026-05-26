from flask import Blueprint, request, render_template, flash, Response
import requests
import os
from ftplib import FTP

ssrf_bp = Blueprint('ssrf', __name__)

@ssrf_bp.route("/ssrf", methods=["GET", "POST"])
def ssrf():
    if request.method == "POST":
        url = request.form.get('url')

        if url:
            try:
                blocked_urls = ["hihi"]

                if any(blocked_url in url for blocked_url in blocked_urls):
                    flash("Không thể truy cập các URL nội bộ hoặc URL không hợp lệ!", "danger")
                    return render_template('ssrf_form.html')

                elif url.startswith("file://"):
                    file_path = url.replace("file://", "", 1)
                    print(f"Attempting to read file at: {file_path}")

                    if os.path.exists(file_path):
                        with open(file_path, "r", encoding="utf-8") as f:
                            return Response(f.read(), mimetype="text/plain")
                    else:
                        return Response(f"File không tồn tại hoặc không thể truy cập! Đường dẫn: {file_path}", mimetype="text/plain")

                elif url.startswith("ftp://"):
                    try:
                        ftp_info = url.replace("ftp://", "", 1).split("/")
                        ftp_host = ftp_info[0]
                        ftp_file = "/".join(ftp_info[1:])  

                        ftp = FTP(ftp_host)
                        ftp.login()

                        file_content = []
                        ftp.retrlines(f"RETR {ftp_file}", file_content.append)
                        ftp.quit()

                        return Response("\n".join(file_content), mimetype="text/plain")

                    except Exception as e:
                        return Response(f"Lỗi khi truy cập FTP: {str(e)}", mimetype="text/plain")

                else:
                    try:
                        response = requests.get(url)
                        return Response(response.content, status=response.status_code, content_type=response.headers.get("Content-Type", "text/html"))
                    except requests.exceptions.RequestException as e:
                        return Response(f"Lỗi HTTP: {str(e)}", mimetype="text/plain")

            except Exception as e:
                return Response(f"Error: {str(e)}", mimetype="text/plain")

    return render_template('ssrf_form.html')
