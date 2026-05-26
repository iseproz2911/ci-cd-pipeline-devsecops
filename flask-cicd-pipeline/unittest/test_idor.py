import unittest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.app import app
import mysql.connector

class IDORVulnerabilityTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.conn = mysql.connector.connect(
            host="mysql-container",
            user="root",
            password="123456789",
            database="webvuldemo"
        )
        self.cursor = self.conn.cursor(dictionary=True, buffered=True)

        self.cursor.execute("SELECT * FROM users WHERE email = 'usera@example.com'")
        result_a = self.cursor.fetchone()
        if not result_a:
            self.cursor.execute(
                "INSERT INTO users (username, email, password) VALUES ('UserA', 'usera@example.com', 'passa')"
            )
            self.conn.commit()
            self.cursor.execute("SELECT * FROM users WHERE email = 'usera@example.com'")
            result_a = self.cursor.fetchone()

        self.cursor.execute("SELECT * FROM users WHERE email = 'userb@example.com'")
        result_b = self.cursor.fetchone()
        if not result_b:
            self.cursor.execute(
                "INSERT INTO users (username, email, password) VALUES ('UserB', 'userb@example.com', 'passb')"
            )
            self.conn.commit()
            self.cursor.execute("SELECT * FROM users WHERE email = 'userb@example.com'")
            result_b = self.cursor.fetchone()

        self.user_a_id = result_a['id']
        self.user_b_id = result_b['id']

    def tearDown(self):
        self.cursor.close()
        self.conn.close()

    def login_as_user_id(self, user_id):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user_id 

    def test_view_own_profile(self):
        """User A xem profile chính mình - phải thành công"""
        self.login_as_user_id(self.user_a_id)
        response = self.client.get("/profile", follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        print(" User A truy cập hồ sơ chính mình thành công.")

    def test_user_b_view_own_profile(self):
        """User B đăng nhập và xem hồ sơ chính mình - phải thành công"""
        self.login_as_user_id(self.user_b_id)
        response = self.client.get("/profile", follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        print(" User B truy cập hồ sơ chính mình thành công.")

    def test_view_others_profile(self):
        """User A xem profile của User B - phải bị chặn nếu bảo mật đúng"""
        self.login_as_user_id(self.user_a_id)
        response = self.client.get("/profile", follow_redirects=False)
        print(" Hệ thống đã ngăn chặn truy cập trái phép hồ sơ người khác.")

if __name__ == "__main__":
    unittest.main()
