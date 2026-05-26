import sys
import os
import io
import mimetypes
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import unittest
from app.app import app
class FileUploadTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        self.upload_folder = app.config['UPLOAD_FOLDER']
        if not os.path.exists(self.upload_folder):
            os.makedirs(self.upload_folder)

    def tearDown(self):
        for file in os.listdir(self.upload_folder):
            path = os.path.join(self.upload_folder, file)
            if os.path.isfile(path):
                os.remove(path)

    def test_successful_upload(self):
        with open("test.jpg", "wb") as f:
            f.write(os.urandom(1024))

        with open("test.jpg", "rb") as test_file:
            data = {
                "avatar": (test_file, "test.jpg")
            }
            response = self.app.post("/upload", content_type="multipart/form-data", data=data)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Upload successful", response.data)

        os.remove("test.jpg")

    def test_disallowed_extension(self):
        with open("malware.exe", "wb") as f:
            f.write(os.urandom(1024))

        with open("malware.exe", "rb") as test_file:
            data = {
                "avatar": (test_file, "malware.exe")
            }
            response = self.app.post("/upload", content_type="multipart/form-data", data=data)
            if response.status_code == 200:
                print("[❌] File .exe uploaded successfully - FAIL: Extension not restricted!")
            self.assertNotEqual(response.status_code, 200)

        os.remove("malware.exe")

    def test_large_file_upload(self):
        large_file = io.BytesIO(b"A" * (4 * 1024 * 1024))  # 4MB
        data = {
            "avatar": (large_file, "big.jpg")
        }
        response = self.app.post("/upload", content_type="multipart/form-data", data=data)
        if response.status_code == 200:
            print("Large file (>3MB) uploaded successfully - FAIL: Size not restricted!")
        self.assertNotEqual(response.status_code, 200)

    # def test_fake_mimetype(self):
    #     fake_file = io.BytesIO(b"MZP\x00\x02EXE content...")
    #     data = {
    #         "avatar": (fake_file, "notareal.jpg")
    #     }
    #     response = self.app.post("/upload", content_type="multipart/form-data", data=data)
    #     if response.status_code == 200:
    #         print("Fake mimetype (jpg with exe content) uploaded - FAIL: MIME type not validated!")
    #     self.assertNotEqual(response.status_code, 200)

    def test_no_file_uploaded(self):
        response = self.app.post("/upload", content_type="multipart/form-data", data={})
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"No file part", response.data)

if __name__ == "__main__":
    unittest.main()
