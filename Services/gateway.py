from fastapi import FastAPI, Form, Depends, HTTPException, status, Request
from typing import Optional, List, Dict # (Sửa)
from enum import Enum # (Mới)
import requests
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel 

# --- Pydantic Models (Thêm model mới) ---
class SaveFavoritePayload(BaseModel):
    itinerary_id: int

class PostCommentPayload(BaseModel):
    itinerary_id: int
    content: str

class ProfileUpdatePayload(BaseModel):
    fullname: str
    email: str
    phone: Optional[str] = None
    about_me: Optional[str] = None
    avatar_url: Optional[str] = None
    is_email_visible: bool
    is_phone_visible: bool

class GenderFilter(str, Enum):
    any = "any"
    male = "male"
    female = "female"

class CreateGroupPayload(BaseModel):
    group_name: str
    description: Optional[str] = None
    itinerary_id: Optional[int] = None
    filter_min_age: int = 18
    filter_gender: GenderFilter = GenderFilter.any
    filter_interests: Optional[str] = None
    filter_languages: Optional[str] = None

# (MỚI) Pydantic model cho UC09
class AddDestinationPayload(BaseModel):
    name: str
    description: Optional[str] = None
    address: str # Sẽ dùng để geocode
    category: str
    estimated_cost: float
    estimated_duration_hours: float

# --- Khởi tạo và Dịch vụ ---
gateway = FastAPI(title="API Gateway (BFF)")

AUTH_SERVICE = "http://127.0.0.1:8001"
ITINERARY_SERVICE = "http://127.0.0.1:8004"
MAP_SERVICE = "http://127.0.0.1:8003"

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

# --- (NÂNG CẤP) get_current_user để trả về ROLE ---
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
        role: str = payload.get("role") # (MỚI) Lấy role
        
        if username is None or user_id is None or role is None:
            raise credentials_exception
        # (SỬA) Trả về role
        return {"username": username, "id": user_id, "email": payload.get("email"), "role": role}
        
    except JWTError as e:
        print(f"JWT Error: {e}")
        raise credentials_exception

# (MỚI) Dependency để check quyền Contributor/Moderator
async def get_contributor_user(current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["Contributor", "Moderator"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền thực hiện chức năng này."
        )
    return current_user

# --- Các API Authentication (Không đổi) ---
@gateway.post("/bff/login")
def bff_login(username: str = Form(...), password: str = Form(...)):
    res = requests.post(f"{AUTH_SERVICE}/auth/login", 
                        data={"username": username, "password": password})
    return res.json()

@gateway.post("/bff/register")
def bff_register(
    fullname: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    # ... (Giữ nguyên)
    data = { "fullname": fullname, "username": username, "email": email, "password": password }
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/register", data=data)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service is unreachable.")

# --- Các API Lộ trình (Itinerary) (Không đổi) ---
@gateway.post("/bff/suggest-itinerary")
def bff_suggest_itinerary(
    duration: float = Form(...),
    budget: float = Form(...),
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    payload = { "duration": duration, "budget": budget }
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/suggest", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/create-itinerary")
async def bff_create_itinerary(
    request: Request, 
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    payload = await request.json()
    payload['user_id'] = current_user['id']
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/create", json=payload )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/get-public-itineraries")
def bff_get_public_itineraries(
    query: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    payload = {}
    if query: payload['query'] = query
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/get-public", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/find-location")
def bff_find_location(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    payload = { "query": query }
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.get("/bff/itinerary-details/{itinerary_id}")
def bff_get_itinerary_details(
    itinerary_id: int,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    try:
        params = {'user_id': current_user['id']}
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/details/{itinerary_id}", params=params)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/save-favorite")
def bff_save_favorite(
    payload: SaveFavoritePayload,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    json_payload = {"user_id": current_user['id'], "itinerary_id": payload.itinerary_id}
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/save-favorite", json=json_payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/post-comment")
def bff_post_comment(
    payload: PostCommentPayload,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    json_payload = {"user_id": current_user['id'], "itinerary_id": payload.itinerary_id, "content": payload.content}
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/post-comment", json=json_payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- Các API Profile (Không đổi) ---
@gateway.get("/bff/profile")
def bff_get_my_profile(current_user: dict = Depends(get_current_user)):
    # ... (Giữ nguyên)
    try:
        res = requests.get(f"{AUTH_SERVICE}/auth/profile", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@gateway.post("/bff/profile")
def bff_update_my_profile(
    payload: ProfileUpdatePayload,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/profile", params={'user_id': current_user['id']}, json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@gateway.get("/bff/get-saved-itineraries")
def bff_get_my_saved_itineraries(current_user: dict = Depends(get_current_user)):
    # ... (Giữ nguyên)
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/get-saved-itineraries", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.get("/bff/user-profile/{username}")
def bff_get_public_user_profile(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    try:
        res = requests.get(f"{AUTH_SERVICE}/auth/user-profile/{username}")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@gateway.get("/bff/user-created-itineraries/{username}")
def bff_get_user_created_itineraries(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/user-created-itineraries/{username}", params={'viewer_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- Các API Nhóm (Groups) (Không đổi) ---
@gateway.post("/bff/groups/create")
def bff_create_group_from_modal(
    payload: CreateGroupPayload,
    current_user: dict = Depends(get_current_user)
):
    # ... (Giữ nguyên)
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/create", params={'owner_id': current_user['id']}, json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.get("/bff/groups")
def bff_get_groups(current_user: dict = Depends(get_current_user)):
    # ... (Giữ nguyên)
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# ... (Giữ nguyên các API 8, 9, 10, 11 cho my-group)
@gateway.get("/bff/groups/my-status")
def bff_get_my_group_status(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups/my-status", params={'user_id': current_user['id']})
        return res.json()
    except requests.ConnectionError:
        return {"in_group": False}

@gateway.post("/bff/groups/join")
def bff_join_group(payload: Dict[str, int], current_user: dict = Depends(get_current_user)):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/join", params={'user_id': current_user['id']}, json=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

@gateway.post("/bff/groups/leave")
def bff_leave_group(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/leave", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

@gateway.get("/bff/groups/my-group-details")
def bff_get_my_group_details(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups/my-group-details", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

# === (MỚI) API 12: UC09 - Geocode một địa chỉ ===
@gateway.post("/bff/geocode")
def bff_geocode(
    address: str = Form(...),
    current_user: dict = Depends(get_contributor_user) # Chỉ Contributor mới được gọi
):
    print(f"Gateway: Contributor '{current_user['username']}' đang geocode địa chỉ: {address}")
    try:
        res = requests.post(
            f"{MAP_SERVICE}/map/geocode", 
            json={"address": address}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Map service (8003) không hoạt động.")

# === (MỚI) API 13: UC09 - Thêm địa điểm mới ===
@gateway.post("/bff/destinations/add")
def bff_add_destination(
    payload: AddDestinationPayload,
    current_user: dict = Depends(get_contributor_user) # Chỉ Contributor mới được gọi
):
    print(f"Gateway: Contributor '{current_user['username']}' đang thêm địa điểm: {payload.name}")
    try:
        # Gửi payload (dữ liệu) và contributor_id (từ token)
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/destinations/add",
            params={'contributor_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")