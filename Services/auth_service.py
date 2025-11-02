from fastapi import FastAPI, Form, HTTPException
import mysql.connector
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from datetime import datetime, timedelta, timezone
import time
import requests # <-- 1. Thêm import này

auth_app = FastAPI(title="Auth Service")

# --- 2. Định nghĩa URL của Mail Service ---
# (Đúng như service giữa kỳ của ông)
MAIL_SERVICE_URL = "http://127.0.0.1:8005/send-mail" 

auth_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="travel_db" # <-- Đã trỏ đúng CSDL của dự án Final
    )


SECRET_KEY = "this-is-SOA-121-Super-Secret-Key" 
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    now_utc = datetime.now(timezone.utc) 
    
    if expires_delta:
        expire = now_utc + expires_delta
    else:
        expire = now_utc + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    to_encode.update({"iat": now_utc})
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# --- 3. Hàm gọi Mail Service (thay thế smtplib) ---
def send_registration_email_service(to_email: str, fullname: str):
    """
    Gửi email chào mừng bằng cách gọi đến Mail Service (Port 8005).
    """
    try:
        # Nội dung email
        subject = "Chào mừng bạn đến với Pocket Trip!"
        body = f"""
        <!DOCTYPE html>
        <html lang="vi">
        <head><meta charset="UTF-8"></head>
        <body style="font-family: Arial, sans-serif;">
            <h2>Chào mừng {fullname},</h2>
            <p>Cảm ơn bạn đã đăng ký tài khoản tại Pocket Trip!</p>
            <p>Chúc bạn có những chuyến đi ngắn ngày thật vui vẻ.</p>
            <br>
            <p>Trân trọng,</p>
            <p><b>Đội ngũ Pocket Trip</b></p>
        </body>
        </html>
        """
        
        # Tạo payload dạng Form data, giống hệt cách otp_service đã gọi
        email_data = {
            "to_email": to_email,
            "subject": subject,
            "body": body
        }

        # Gửi request đến service mail
        res = requests.post(MAIL_SERVICE_URL, data=email_data, timeout=5)
        
        if res.status_code == 200:
            print(f"AuthService: Da gui yeu cau email den MailService cho: {to_email}")
        else:
            print(f"!!! LOI MAIL SERVICE: Service tra ve ma {res.status_code}. Response: {res.text}")

    except requests.RequestException as e:
        # Nếu service mail bị lỗi, không làm hỏng flow đăng ký
        print(f"!!! LOI GUI EMAIL: Khong the ket noi den Mail Service ({MAIL_SERVICE_URL}). Loi: {e}")

# ---------------- Login (Giữ nguyên) ----------------
@auth_app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
        SELECT id, username, email, fullname, role, avatar_url 
        FROM users 
        WHERE (username = %s OR email = %s) AND password_hash = SHA2(%s, 256)
    """
    
    cursor.execute(query, (username, username, password))
    user = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if user:
        expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        token_data = {
            "sub": user["username"], 
            "id": user["id"], 
            "email": user["email"],
            "role": user["role"]
        }
        
        access_token = create_access_token(data=token_data, expires_delta=expires)
        
        return {
            "status": "success", 
            "access_token": access_token, 
            "token_type": "bearer",
            "user": user
        }
    else:
        raise HTTPException(
            status_code=401, 
            detail="Email/Username hoặc Mật khẩu không chính xác!",
            headers={"WWW-Authenticate": "Bearer"},
        )

# --- 4. Endpoint Đăng Ký (Mới) ---
@auth_app.post("/auth/register")
def register(
    fullname: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Kiểm tra xem username hoặc email đã tồn tại chưa
    query_check = "SELECT id FROM users WHERE username = %s OR email = %s"
    cursor.execute(query_check, (username, email))
    existing_user = cursor.fetchone()
    
    if existing_user:
        cursor.close()
        conn.close()
        raise HTTPException(
            status_code=409, 
            detail="Tên đăng nhập hoặc Email đã tồn tại."
        )
        
    # 2. Nếu chưa tồn tại, thêm người dùng mới
    query_insert = """
        INSERT INTO users (fullname, username, email, password_hash)
        VALUES (%s, %s, %s, SHA2(%s, 256))
    """
    try:
        cursor.execute(query_insert, (fullname, username, email, password))
        conn.commit()
        
        # 3. GỌI HÀM GỬI EMAIL MỚI
        # (Chạy nền, không làm gián đoạn nếu lỗi)
        send_registration_email_service(to_email=email, fullname=fullname)
        
        return {
            "status": "success",
            "message": "Đăng ký tài khoản thành công."
        }
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
        
    finally:
        cursor.close()
        conn.close()