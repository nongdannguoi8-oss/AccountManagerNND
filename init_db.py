import sqlite3
import os
from werkzeug.security import generate_password_hash

# Tên database mới
NEW_DATABASE = 'app_data.sqlite'

# Lấy đường dẫn tuyệt đối
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, NEW_DATABASE)

# Thông tin tài khoản của bạn
USERNAME = "NghiNongDan"
PASSWORD = "GuCp05@@"

# Mã hóa mật khẩu (Rất quan trọng)
hashed_password = generate_password_hash(PASSWORD, method='pbkdf2:sha256')

# Xóa DB cũ nếu có (để chạy lại cho sạch)
if os.path.exists(db_path):
    os.remove(db_path)
    print("Đã xóa database cũ.")

# Tạo kết nối và tạo bảng
try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Tạo bảng 'users'
    cursor.execute('''
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    ''')
    print("Đã tạo bảng 'users' thành công.")

    # Thêm tài khoản Admin của bạn
    cursor.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (USERNAME, hashed_password)
    )
    print(f"Đã tạo tài khoản admin: {USERNAME}")

    # (Tùy chọn) Tạo bảng 'user_settings' (để dành cho sau này)
    cursor.execute('''
    CREATE TABLE user_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        setting_name TEXT NOT NULL,
        setting_value TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    print("Đã tạo bảng 'user_settings' (để dành).")

    conn.commit()
    conn.close()
    
    print(f"Tạo file {NEW_DATABASE} thành công!")

except Exception as e:
    print(f"Có lỗi xảy ra: {e}")