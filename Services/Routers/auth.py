from fastapi import APIRouter, Form, HTTPException, Depends
import requests
from Services.dependencies import get_current_user

router = APIRouter(prefix="/bff", tags=["Authentication"])

AUTH_SERVICE = "http://127.0.0.1:8001"

@router.post("/login")
def bff_login(username: str = Form(...), password: str = Form(...)):
    res = requests.post(f"{AUTH_SERVICE}/auth/login", 
                        data={"username": username, "password": password})
    return res.json()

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
        raise HTTPException(status_code=503, detail="Auth service is unreachable.")