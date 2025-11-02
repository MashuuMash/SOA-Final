from fastapi import FastAPI, Form, Depends, HTTPException, status, Request
import requests
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

gateway = FastAPI(title="API Gateway (BFF)")

AUTH_SERVICE = "http://127.0.0.1:8001"

gateway.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
SECRET_KEY = "this-is-SOA-121-Super-Secret-Key"
ALGORITHM = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/bff/login")

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        
        if username is None or user_id is None:
            raise credentials_exception
        return {"username": username, "id": user_id, "email": payload.get("email")}
        
    except JWTError as e:
        print(f"JWT Error: {e}")
        raise credentials_exception

# ----------------- Login Call -----------------------
@gateway.post("/bff/login")
def bff_login(username: str = Form(...), password: str = Form(...)):
    # Chỉ đơn giản là gọi đến Auth Service và trả kết quả về
    res = requests.post(f"{AUTH_SERVICE}/auth/login", 
                        data={"username": username, "password": password})
    return res.json()

# ----------------- Register Call -----------------------
@gateway.post("/bff/register")
def bff_register(
    fullname: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    # Tạo payload để gửi đi
    data = {
        "fullname": fullname,
        "username": username,
        "email": email,
        "password": password
    }
    
    # Gọi đến Auth Service (endpoint /auth/register ta vừa tạo ở Bước 2)
    try:
        # Nhớ là AUTH_SERVICE đã được định nghĩa ở đầu file
        res = requests.post(f"{AUTH_SERVICE}/auth/register", data=data)
        
        # Xử lý nếu có lỗi từ Auth Service (ví dụ: 409 Username đã tồn tại)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
            
        return res.json()
        
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service is unreachable.")