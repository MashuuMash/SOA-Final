from fastapi import APIRouter, Form, HTTPException
import requests

router = APIRouter(prefix="/bff", tags=["Authentication"])

AUTH_SERVICE = "http://127.0.0.1:8001"

@router.post("/login")
def bff_login(username: str = Form(...), password: str = Form(...)):
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/login", 
                            data={"username": username, "password": password})
        if res.status_code != 200:
            # Trả về lỗi từ Auth Service
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@router.post("/register")
def bff_register(
    fullname: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    data = { "fullname": fullname, "username": username, "email": email, "password": password }
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/register", data=data)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@router.post("/forgot-password")
def bff_forgot_password(email: str = Form(...)):
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/forgot-password", data={"email": email})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service không phản hồi.")

@router.post("/reset-password")
def bff_reset_password(
    email: str = Form(...),
    otp: str = Form(...),
    new_password: str = Form(...)
):
    data = {"email": email, "otp": otp, "new_password": new_password}
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/reset-password", data=data)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service không phản hồi.")