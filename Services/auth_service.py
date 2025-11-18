from fastapi import FastAPI, Form, HTTPException, Query
import mysql.connector
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from jose import JWTError, jwt
from datetime import datetime, timedelta, timezone
import secrets
import random
import string
import time
import requests 
from pydantic import BaseModel # (MỚI)
from typing import Optional # (MỚI)
import json # (MỚI)
import decimal # (MỚI)


class UpdateRolePayload(BaseModel):
    user_id: int
    new_role: str

auth_app = FastAPI(title="Auth Service")

MAIL_SERVICE_URL = "http://127.0.0.1:8002/send-mail"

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
        database="travel_db" 
    )

# --- (MỚI) JSON Converter (để xử lý datetime, decimal) ---
def json_converter(o):
    if isinstance(o, decimal.Decimal):
        return float(o)
    if isinstance(o, datetime):
        return o.isoformat() 
    raise TypeError

# --- (MỚI) Pydantic model cho việc CẬP NHẬT Profile ---
class ProfileUpdatePayload(BaseModel):
    fullname: str
    email: str
    phone: Optional[str] = None
    about_me: Optional[str] = None
    avatar_url: Optional[str] = None
    is_email_visible: bool
    is_phone_visible: bool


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

def send_registration_email_service(to_email: str, fullname: str):
    try:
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
        email_data = { "to_email": to_email, "subject": subject, "body": body }
        res = requests.post(MAIL_SERVICE_URL, data=email_data, timeout=5)
        
        if res.status_code == 200:
            print(f"AuthService: Da gui yeu cau email den MailService cho: {to_email}")
        else:
            print(f"!!! LOI MAIL SERVICE: Service tra ve ma {res.status_code}. Response: {res.text}")
    except requests.RequestException as e:
        print(f"!!! LOI GUI EMAIL: Khong the ket noi den Mail Service ({MAIL_SERVICE_URL}). Loi: {e}")

def send_reset_email_service(to_email: str, reset_link: str):
    try:
        subject = "Yêu cầu khôi phục mật khẩu - Pocket Trip"
        body = f"""
        <!DOCTYPE html>
        <html lang="vi">
        <body style="font-family: Arial, sans-serif;">
            <h2>Khôi phục mật khẩu</h2>
            <p>Chúng tôi nhận được yêu cầu khôi phục mật khẩu cho tài khoản của bạn.</p>
            <p>Vui lòng nhấp vào liên kết dưới đây để đặt lại mật khẩu (Liên kết hết hạn sau 15 phút):</p>
            <p>
                <a href="{reset_link}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    Đặt lại mật khẩu
                </a>
            </p>
            <p>Nếu bạn không yêu cầu, vui lòng bỏ qua email này.</p>
        </body>
        </html>
        """
        email_data = { "to_email": to_email, "subject": subject, "body": body }
        requests.post(MAIL_SERVICE_URL, data=email_data, timeout=5)
    except Exception as e:
        print(f"Lỗi gửi email reset: {e}")

# ---------------- Login ----------------
@auth_app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
        SELECT id, username, email, fullname, role, avatar_url, 
               about_me, phone, is_phone_visible, is_email_visible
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
        
        return JSONResponse(content={
            "status": "success", 
            "access_token": access_token, 
            "token_type": "bearer",
            "user": json.loads(json.dumps(user, default=json_converter)) # (MỚI) Dùng converter
        })
    else:
        raise HTTPException(
            status_code=401, 
            detail="Email/Username hoặc Mật khẩu không chính xác!",
            headers={"WWW-Authenticate": "Bearer"},
        )

# ---------------- Register ----------------
@auth_app.post("/auth/register")
def register(
    fullname: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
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
        
    query_insert = """
        INSERT INTO users (fullname, username, email, password_hash)
        VALUES (%s, %s, %s, SHA2(%s, 256))
    """
    try:
        cursor.execute(query_insert, (fullname, username, email, password))
        conn.commit()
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

# === (MỚI) API 1: Lấy hồ sơ của chính mình (cho trang edit_profile.js) ===
@auth_app.get("/auth/profile")
def get_my_profile(user_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Lấy TẤT CẢ thông tin để điền vào form edit
    query = """
        SELECT id, username, email, fullname, role, avatar_url, 
               about_me, phone, is_phone_visible, is_email_visible
        FROM users 
        WHERE id = %s
    """
    try:
        cursor.execute(query, (user_id,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
        
        return JSONResponse(content=json.loads(json.dumps(user, default=json_converter)))
        
    except mysql.connector.Error as err:
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 2: Cập nhật hồ sơ của chính mình (cho trang edit_profile.js) ===
@auth_app.post("/auth/profile")
def update_my_profile(
    payload: ProfileUpdatePayload,
    user_id: int = Query(...)
):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
        UPDATE users 
        SET 
            fullname = %s, 
            email = %s, 
            phone = %s,
            about_me = %s,
            avatar_url = %s,
            is_email_visible = %s,
            is_phone_visible = %s
        WHERE id = %s
    """
    try:
        # Kiểm tra xem email mới có bị trùng không (nếu email có thay đổi)
        check_email_query = "SELECT id FROM users WHERE email = %s AND id != %s"
        cursor.execute(check_email_query, (payload.email, user_id))
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail="Email này đã được sử dụng bởi tài khoản khác.")

        cursor.execute(query, (
            payload.fullname,
            payload.email,
            payload.phone,
            payload.about_me,
            payload.avatar_url,
            payload.is_email_visible,
            payload.is_phone_visible,
            user_id
        ))
        conn.commit()
        
        # Lấy lại thông tin user đã cập nhật để trả về
        cursor.execute("SELECT id, username, email, fullname, role, avatar_url, about_me, phone, is_phone_visible, is_email_visible FROM users WHERE id = %s", (user_id,))
        updated_user = cursor.fetchone()

        return JSONResponse(content={
            "status": "success",
            "message": "Cập nhật hồ sơ thành công!",
            "user": json.loads(json.dumps(updated_user, default=json_converter))
        })
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 3: Lấy hồ sơ CÔNG KHAI của người khác (cho trang profile.js) ===
@auth_app.get("/auth/user-profile/{username}")
def get_public_user_profile(username: str):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Dùng CASE để chỉ trả về thông tin nếu cờ 'visible' = 1 (True)
    query = """
        SELECT 
            id, 
            username, 
            fullname, 
            avatar_url, 
            about_me,
            role,
            created_at,
            is_email_visible, 
            is_phone_visible,
            CASE 
                WHEN is_email_visible = 1 THEN email 
                ELSE NULL 
            END AS email,
            CASE 
                WHEN is_phone_visible = 1 THEN phone 
                ELSE NULL 
            END AS phone
        FROM users 
        WHERE username = %s
    """
    try:
        cursor.execute(query, (username,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
        
        return JSONResponse(content=json.loads(json.dumps(user, default=json_converter)))
        
    except mysql.connector.Error as err:
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 4: UC15 - Admin lấy danh sách gợi ý thăng cấp ===
@auth_app.get("/auth/admin/suggested-contributors")
def get_suggested_contributors(admin_id: int = Query(...)):
    print(f"AuthService: Admin {admin_id} đang lấy danh sách gợi ý Contributor.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    # (LOGIC CỦA BẠN) Lấy các Traveler có điểm > 50 (ví dụ)
    # Và không phải là Moderator
    query = """
        SELECT id, username, fullname, email, contribution_points
        FROM users 
        WHERE role = 'Traveler' AND contribution_points >= 50
        ORDER BY contribution_points DESC
    """
    try:
        cursor.execute(query)
        users = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(users, default=json_converter)))
    except mysql.connector.Error as err:
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 5: UC15 - Admin thăng cấp/giáng cấp User ===
@auth_app.post("/auth/admin/update-role")
def update_user_role(payload: UpdateRolePayload, admin_id: int = Query(...)):
    print(f"AuthService: Admin {admin_id} đang đổi role cho user {payload.user_id}.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()

    # Chỉ cho phép đổi thành Traveler hoặc Contributor (không thể tự tạo Moderator)
    if payload.new_role not in ['Traveler', 'Contributor']:
        raise HTTPException(status_code=400, detail="Vai trò không hợp lệ.")

    query = "UPDATE users SET role = %s WHERE id = %s AND role != 'Moderator'" # Không cho đổi role của Moderator khác

    try:
        cursor.execute(query, (payload.new_role, payload.user_id))
        conn.commit()
        
        if cursor.rowcount == 0:
             raise HTTPException(status_code=404, detail="Không tìm thấy người dùng hoặc không thể thay đổi vai trò của Moderator.")

        return {"status": "success", "message": f"Đã cập nhật vai trò cho user {payload.user_id}."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# Thêm vào cuối file auth_service.py
@auth_app.post("/auth/forgot-password")
def forgot_password(email: str = Form(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # 1. Kiểm tra email
        cursor.execute("SELECT id, fullname FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        
        if user:
            # 2. Tạo OTP 6 số ngẫu nhiên
            otp = ''.join(random.choices(string.digits, k=6))
            
            # 3. Hết hạn sau 5 phút
            expires_at = datetime.now() + timedelta(minutes=5)
            
            # 4. Lưu OTP (Xóa cái cũ trước)
            cursor.execute("DELETE FROM password_resets WHERE email = %s", (email,))
            cursor.execute("INSERT INTO password_resets (email, token, expires_at) VALUES (%s, %s, %s)", 
                           (email, otp, expires_at))
            conn.commit()
            
            # 5. Gửi Email chứa OTP
            subject = "Mã xác nhận khôi phục mật khẩu - Pocket Trip"
            body = f"""
            <!DOCTYPE html>
            <html lang="vi">
            <body style="font-family: Arial, sans-serif;">
                <h3>Xin chào {user['fullname']},</h3>
                <p>Bạn đã yêu cầu đặt lại mật khẩu. Đây là mã OTP của bạn:</p>
                <h1 style="color: #007bff; letter-spacing: 5px;">{otp}</h1>
                <p>Mã này sẽ hết hạn sau 5 phút. Tuyệt đối không chia sẻ mã này cho ai.</p>
            </body>
            </html>
            """
            email_data = { "to_email": email, "subject": subject, "body": body }
            try:
                requests.post(MAIL_SERVICE_URL, data=email_data, timeout=5)
            except:
                print("Lỗi gửi mail nhưng vẫn tiếp tục quy trình.")
            
        return {"status": "success", "message": "Đã gửi mã OTP đến email (nếu tồn tại)."}

    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

@auth_app.post("/auth/reset-password")
def reset_password_with_otp(
    email: str = Form(...),
    otp: str = Form(...),
    new_password: str = Form(...)
):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # 1. Kiểm tra OTP có khớp và còn hạn không
        query = """
            SELECT * FROM password_resets 
            WHERE email = %s AND token = %s AND expires_at > NOW()
        """
        cursor.execute(query, (email, otp))
        record = cursor.fetchone()
        
        if not record:
            raise HTTPException(status_code=400, detail="Mã OTP không chính xác hoặc đã hết hạn.")
            
        # 2. Cập nhật mật khẩu mới (Dùng SHA2 giống lúc đăng ký)
        update_query = "UPDATE users SET password_hash = SHA2(%s, 256) WHERE email = %s"
        cursor.execute(update_query, (new_password, email))
        
        # 3. Xóa OTP sau khi dùng xong
        cursor.execute("DELETE FROM password_resets WHERE email = %s", (email,))
        conn.commit()
        
        return {"status": "success", "message": "Đổi mật khẩu thành công. Vui lòng đăng nhập lại."}

    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()