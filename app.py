import sqlite3
import os
# Thêm các thư viện mới
from flask import (
    Flask, render_template, request, redirect, url_for, flash, jsonify
)
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user, 
    login_required, current_user
)
from werkzeug.security import check_password_hash

# --- CẤU HÌNH ỨNG DỤNG ---
app = Flask(__name__)
# Cần có 'secret_key' để quản lý session
app.config['SECRET_KEY'] = 'mot-chuoi-bi-mat-nao-do-that-dai-va-kho-doan' 

basedir = os.path.abspath(os.path.dirname(__file__))

# Database 1: MaxCare (Read-Only)
DB_MAXCARE = os.path.join(basedir, 'db_maxcare.sqlite')
# Database 2: Users & Settings
DB_APP_DATA = os.path.join(basedir, 'app_data.sqlite')

# --- CẤU HÌNH FLASK-LOGIN ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Tên hàm (route) của trang đăng nhập
login_manager.login_message = "Vui lòng đăng nhập để xem trang này."

# --- LỚP (CLASS) USER ---
# Cần thiết cho Flask-Login
class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username

# Hàm này cho Flask-Login biết cách tải thông tin user từ ID
@login_manager.user_loader
def load_user(user_id):
    conn = get_app_db_connection()
    user_data = conn.execute(
        'SELECT id, username FROM users WHERE id = ?', (user_id,)
    ).fetchone()
    conn.close()
    if user_data:
        return User(id=user_data['id'], username=user_data['username'])
    return None

# --- HÀM KẾT NỐI DATABASE ---
def get_maxcare_db_connection():
    # Chỉ đọc từ db_maxcare.sqlite
    # URI=True cho phép chế độ read-only (ro)
    db_uri = f'file:{DB_MAXCARE}?mode=ro'
    conn = sqlite3.connect(db_uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn

def get_app_db_connection():
    # Đọc/Ghi từ db_app_data.sqlite
    conn = sqlite3.connect(DB_APP_DATA)
    conn.row_factory = sqlite3.Row
    return conn

# --- DANH SÁCH CỘT (TỪ LẦN TRƯỚC) ---
DISPLAY_CONFIG = {
    'pass': 'Mật khẩu', 'fa2': 'Mã 2FA', 'token': 'Token', 'cookie': 'Cookie', 'email': 'Email',
    'passmail': 'Mật khẩu mail', 'mailrecovery': 'Mail khôi phục', 'passmailrecovery': 'Pass mail khôi phục',
    'name': 'Tên', 'follow': 'Theo dõi', 'friends': 'Bạn bè', 'groups': 'Nhóm', 'pages': 'Page',
    'cookieHotmail': 'Cookie Hotmail', 'birthday': 'Ngày sinh', 'phone': 'Phone', 'gender': 'Giới tính',
    'useragent': 'Useragent', 'proxy': 'Proxy', 'dateCreateAcc': 'Ngày tạo', 'avatar': 'Avatar',
    'profile': 'Profile', 'interactEnd': 'Tương tác cuối', 'status': 'Tình trạng', 'idfile': 'Thư mục',
    'ghiChu': 'Ghi chú', 'dating': 'Dating', 'status282': 'Status 282', 'ads': 'Ads', 'bm': 'BM',
    'location': 'Location', 'hometown': 'Hometown', 'currentCity': 'Current City', 'job': 'Job',
    'fbBlock': 'Fb Block', 'wallPosts': 'Wall posts'
}
DEFAULT_CHECKED = [
    'pass', 'fa2', 'token', 'cookie', 'email', 'passmail', 'mailrecovery', 'name', 'friends', 
    'groups', 'gender', 'proxy', 'interactEnd', 'status', 'idfile', 'ghiChu'
]

# --- ROUTE: TRANG CHỦ (ĐÃ BẢO VỆ) ---
@app.route('/')
@login_required  # <-- CHỈ NGƯỜI DÙNG ĐÃ ĐĂNG NHẬP MỚI VÀO ĐƯỢC
def index():
    folder_ids = request.args.getlist('folder_filter')
    limit = request.args.get('limit', 50, type=int)
    page = request.args.get('page', 1, type=int)
    offset = (page - 1) * limit

    # Kết nối Read-Only tới DB MaxCare
    try:
        conn = get_maxcare_db_connection()
    except sqlite3.OperationalError as e:
        flash(f"LỖI NGHIÊM TRỌNG: Không thể đọc file db_maxcare.sqlite! Chi tiết: {e}")
        return render_template("error.html", error_message=e)

    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(accounts)")
    columns_info = cursor.fetchall()
    column_names = [info['name'] for info in columns_info]

    sql = 'SELECT * FROM accounts'
    sql_count = 'SELECT COUNT(id) FROM accounts'
    params, count_params = [], []

    if folder_ids:
        placeholders = ', '.join('?' for _ in folder_ids)
        sql += f' WHERE idfile IN ({placeholders})'
        sql_count += f' WHERE idfile IN ({placeholders})'
        params.extend(folder_ids)
        count_params.extend(folder_ids)

    sql += ' LIMIT ? OFFSET ?'
    params.extend([limit, offset])

    accounts = conn.execute(sql, tuple(params)).fetchall()
    total_accounts = conn.execute(sql_count, tuple(count_params)).fetchone()[0]
    folders = conn.execute('SELECT id, name FROM files').fetchall()
    
    total_pages = 1
    if total_accounts > 0 and limit > 0:
        total_pages = (total_accounts + limit - 1) // limit

    conn.close()
    
    # Chúng ta sẽ gửi `current_user` cho template để hiển thị
    return render_template(
        'index.html', 
        accounts=accounts,
        folders=folders,
        column_names=column_names,
        display_config=DISPLAY_CONFIG, 
        default_checked=DEFAULT_CHECKED,
        current_page=page,
        total_pages=total_pages,
        current_limit=limit,
        selected_folders=folder_ids,
        current_user=current_user # Gửi thông tin user đang đăng nhập
    )

# --- ROUTE: TRANG ĐĂNG NHẬP ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_app_db_connection()
        user_data = conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        conn.close()

        # Kiểm tra user và mật khẩu đã mã hóa
        if user_data and check_password_hash(user_data['password_hash'], password):
            # Tạo user object và đăng nhập
            user_obj = User(id=user_data['id'], username=user_data['username'])
            login_user(user_obj)
            # Chuyển hướng về trang chủ
            return redirect(url_for('index'))
        else:
            flash('Tên đăng nhập hoặc mật khẩu không đúng.')

    # Nếu là GET, chỉ hiển thị trang login
    return render_template('login.html')

# --- ROUTE: TRANG ĐĂNG XUẤT ---
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# (Tùy chọn) Tạo file templates/error.html để hiển thị lỗi DB
# (Tùy chọn) Tạo file templates/error.html để hiển thị lỗi DB
@app.errorhandler(Exception)
def handle_error(e):
 # Dùng cho các lỗi chung
 return render_template("error.html", error_message=str(e)), 500

#
# --- DÁN 2 ROUTE MỚI CỦA BẠN VÀO ĐÂY ---
#

@app.route('/load_settings', methods=['GET'])
@login_required
def load_settings():
    """
    Tải cài đặt cột của user từ DB và trả về dạng JSON.
    """
    conn = get_app_db_connection()
    settings_data = conn.execute(
        "SELECT setting_name, setting_value FROM user_settings WHERE user_id = ?",
        (current_user.id,)
    ).fetchall()
    conn.close()
    
    settings_map = {row['setting_name']: row['setting_value'] for row in settings_data}
    
    return jsonify(settings_map)


@app.route('/save_settings', methods=['POST'])
@login_required
def save_settings():
    """
    Nhận JSON từ JavaScript và lưu vào DB.
    """
    settings_map = request.json
    if not settings_map:
        return jsonify({'status': 'error', 'message': 'No data provided'}), 400
    
    conn = get_app_db_connection()
    cursor = conn.cursor()
    
    try:
        for key, value in settings_map.items():
            cursor.execute(
                """
                UPDATE user_settings 
                SET setting_value = ? 
                WHERE user_id = ? AND setting_name = ?
                """,
                (str(value).lower(), current_user.id, key)
            )
            
            if cursor.rowcount == 0:
                cursor.execute(
                    """
                    INSERT INTO user_settings (user_id, setting_name, setting_value) 
                    VALUES (?, ?, ?)
                    """,
                    (current_user.id, key, str(value).lower())
                )
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 500
    finally:
        conn.close()
        
    return jsonify({'status': 'success', 'message': 'Settings saved!'})

#
# --- KHỐI CHẠY APP LUÔN LUÔN NẰM CUỐI CÙNG ---
#
if __name__ == '__main__':
    app.run(debug=True) # <--- Dòng này phải nằm THỤT VÀO bên trong 'if'