from fastapi import APIRouter, HTTPException, Depends
import requests
from Services.dependencies import get_current_user
from Services.models import ProfileUpdatePayload

router = APIRouter(prefix="/bff", tags=["Profile"])

AUTH_SERVICE = "http://127.0.0.1:8001"

@router.get("/profile")
def bff_get_my_profile(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{AUTH_SERVICE}/auth/profile", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@router.post("/profile")
def bff_update_my_profile(
    payload: ProfileUpdatePayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/profile", params={'user_id': current_user['id']}, json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@router.get("/user-profile/{username}")
def bff_get_public_user_profile(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.get(f"{AUTH_SERVICE}/auth/user-profile/{username}")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")