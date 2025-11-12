from fastapi import FastAPI, Form, Depends, HTTPException, status, Request
from typing import Optional, List # (MỚI)
import requests
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel 

# (MỚI) Pydantic model để nhận JSON từ frontend
class SaveFavoritePayload(BaseModel):
    itinerary_id: int

class PostCommentPayload(BaseModel):
    itinerary_id: int
    content: str

# (MỚI) Pydantic model cho edit_profile.js
class ProfileUpdatePayload(BaseModel):
    fullname: str
    email: str
    phone: Optional[str] = None
    about_me: Optional[str] = None
    avatar_url: Optional[str] = None
    is_email_visible: bool
    is_phone_visible: bool

gateway = FastAPI(title="API Gateway (BFF)")

AUTH_SERVICE = "http://127.0.0.1:8001"
ITINERARY_SERVICE = "http://127.0.0.1:8004" # Itinerary Service (Port 8004)
MAP_SERVICE = "http://127.0.0.1:8003"       # Map Service (Port 8003)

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
    data = { "fullname": fullname, "username": username, "email": email, "password": password }
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/register", data=data)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service is unreachable.")

# === UC04: Suggest Itinerary ===
@gateway.post("/bff/suggest-itinerary")
def bff_suggest_itinerary(
    duration: float = Form(...),
    budget: float = Form(...),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' yêu cầu gợi ý lộ trình.")
    payload = { "duration": duration, "budget": budget }
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/suggest", # Gọi port 8004
            data=payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === UC05/UC06: Create Itinerary ===
@gateway.post("/bff/create-itinerary")
async def bff_create_itinerary(
    request: Request, 
    current_user: dict = Depends(get_current_user)
):
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    payload['user_id'] = current_user['id']
    print(f"Gateway: User '{current_user['username']}' (ID: {payload['user_id']}) đang tạo lộ trình.")
    
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/create", # Gọi port 8004
            json=payload 
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === UC03 (Trang chủ): Get Public Itineraries ===
@gateway.post("/bff/get-public-itineraries")
def bff_get_public_itineraries(
    query: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang lấy danh sách lộ trình, query={query}")
    payload = {}
    if query:
        payload['query'] = query
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/get-public", # Gọi port 8004
            data=payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === UC05 (Trang tạo): Find Location (Tạm thời bị lỗi Billing) ===
@gateway.post("/bff/find-location")
def bff_find_location(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang tìm địa điểm: {query}")
    payload = { "query": query }
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/find-location", # Gọi port 8004
            data=payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) ENDPOINT 6: UC07 - Get Itinerary Details ===
@gateway.get("/bff/itinerary-details/{itinerary_id}")
def bff_get_itinerary_details(
    itinerary_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Lấy chi tiết lộ trình. Gửi kèm user_id để service kiểm tra
    trạng thái "đã lưu" (is_saved).
    """
    print(f"Gateway: User '{current_user['username']}' đang xem chi tiết lộ trình {itinerary_id}")
    
    try:
        # Truyền user_id qua query params
        params = {'user_id': current_user['id']}
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/details/{itinerary_id}", # Gọi port 8004
            params=params
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) ENDPOINT 7: UC07 - Save to Favorites ===
@gateway.post("/bff/save-favorite")
def bff_save_favorite(
    payload: SaveFavoritePayload,
    current_user: dict = Depends(get_current_user)
):
    """
    Lưu lộ trình vào mục yêu thích.
    """
    print(f"Gateway: User '{current_user['username']}' đang lưu lộ trình {payload.itinerary_id}")
    
    # Gửi user_id từ token và itinerary_id từ payload
    json_payload = {
        "user_id": current_user['id'],
        "itinerary_id": payload.itinerary_id
    }
    
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/save-favorite", # Gọi port 8004
            json=json_payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) ENDPOINT 8: UC07 - Post a Comment ===
@gateway.post("/bff/post-comment")
def bff_post_comment(
    payload: PostCommentPayload,
    current_user: dict = Depends(get_current_user)
):
    """
    Đăng bình luận mới.
    """
    print(f"Gateway: User '{current_user['username']}' đang bình luận lộ trình {payload.itinerary_id}")
    
    json_payload = {
        "user_id": current_user['id'],
        "itinerary_id": payload.itinerary_id,
        "content": payload.content
    }
    
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/post-comment", # Gọi port 8004
            json=json_payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 1: Lấy hồ sơ của chính mình (cho trang edit_profile.js) ===
@gateway.get("/bff/profile")
def bff_get_my_profile(current_user: dict = Depends(get_current_user)):
    print(f"Gateway: User '{current_user['username']}' đang lấy hồ sơ của chính mình.")
    try:
        params = {'user_id': current_user['id']}
        res = requests.get(f"{AUTH_SERVICE}/auth/profile", params=params)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

# === (MỚI) API 2: Cập nhật hồ sơ của chính mình (cho trang edit_profile.js) ===
@gateway.post("/bff/profile")
def bff_update_my_profile(
    payload: ProfileUpdatePayload,
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang cập nhật hồ sơ.")
    try:
        params = {'user_id': current_user['id']}
        res = requests.post(
            f"{AUTH_SERVICE}/auth/profile", 
            params=params,
            json=payload.model_dump() # Gửi dữ liệu JSON
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

# === (MỚI) API 3: Lấy các lộ trình đã lưu (cho trang edit_profile.js) ===
@gateway.get("/bff/get-saved-itineraries")
def bff_get_my_saved_itineraries(current_user: dict = Depends(get_current_user)):
    print(f"Gateway: User '{current_user['username']}' đang lấy các lộ trình đã lưu.")
    try:
        params = {'user_id': current_user['id']}
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/get-saved-itineraries", 
            params=params
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 4: Lấy hồ sơ CÔNG KHAI của người khác (cho trang profile.js) ===
@gateway.get("/bff/user-profile/{username}")
def bff_get_public_user_profile(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang xem hồ sơ của '{username}'.")
    try:
        # Service không cần biết ai đang xem, nó chỉ trả về dữ liệu public
        res = requests.get(f"{AUTH_SERVICE}/auth/user-profile/{username}")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

# === (MỚI) API 5: Lấy các lộ trình ĐÃ TẠO của 1 user (cho trang profile.js) ===
@gateway.get("/bff/user-created-itineraries/{username}")
def bff_get_user_created_itineraries(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang xem lộ trình của '{username}'.")
    try:
        # Gửi viewer_id để service biết người xem có phải chủ nhân không
        params = {'viewer_id': current_user['id']}
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/user-created-itineraries/{username}",
            params=params
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")