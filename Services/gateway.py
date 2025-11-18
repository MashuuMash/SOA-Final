from fastapi import FastAPI, Form, Depends, HTTPException, Query, status, Request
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

class ReviewLocationPayload(BaseModel):
    location_id: int
    action: str

class ReviewCommentPayload(BaseModel):
    report_id: int
    comment_id: int
    action: str #

class ReportPayload(BaseModel):
    report_type: str # 'group' hoặc 'user'
    reason: str
    group_id: int
    reported_user_id: Optional[int] = None

class ReviewGroupReportPayload(BaseModel):
    report_id: int
    group_id: int
    action: str

class ReviewLocationReportPayload(BaseModel):
    report_id: int
    location_id: int
    action: str

# (MỚI) Pydantic model cho UC10
class SuggestEditPayload(BaseModel):
    location_id: int
    name: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    category: Optional[str] = None
    estimated_cost: Optional[float] = None
    estimated_duration_hours: Optional[float] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class ReviewEditSuggestionPayload(BaseModel):
    suggestion_id: int
    location_id: int
    action: str

class UpdateRolePayload(BaseModel):
    user_id: int
    new_role: str

class GroupActionPayload(BaseModel):
    group_id: int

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

async def get_moderator_user(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Moderator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Quản trị viên (Moderator) mới có quyền truy cập."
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
    # (MỚI) Thêm 3 dòng này (cho Yêu cầu 2)
    duration: Optional[float] = Form(None),
    budget: Optional[float] = Form(None),
    page: int = Form(1),
    current_user: dict = Depends(get_current_user)
):
    # (SỬA) Cập nhật payload
    payload = {
        "query": query,
        "duration": duration,
        "budget": budget,
        "page": page
    }
    # Lọc ra giá trị None
    payload = {k: v for k, v in payload.items() if v is not None and v != ''}
    
    try:
        # (SỬA) Gửi data thay vì payload (vì là Form)
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/get-public", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- (MỚI) API 4.A: TÌM TRONG CSDL ---
@gateway.post("/bff/find-location-db")
def bff_find_location_db(
    query: str = Form(...),
    # Giữ lại các tham số tùy chọn
    category: Optional[str] = Form(None),
    max_cost: Optional[float] = Form(None),
    max_duration: Optional[float] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang tìm CSDL: {query}")
    
    # Gói payload để gửi đi
    payload = { 
        "query": query,
        "category": category,
        "max_cost": max_cost,
        "max_duration": max_duration
    }
    # Lọc ra những giá trị None để không gửi chúng đi
    payload = {k: v for k, v in payload.items() if v is not None}

    try:
        # (SỬA) Gửi đến endpoint CSDL mới
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location-db", data=payload)
        
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- (MỚI) API 4.B: TÌM BẰNG API BÊN NGOÀI (VÀ LƯU) ---
@gateway.post("/bff/find-location-api")
def bff_find_location_api(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang tìm API (Map4D): {query}")
    payload = {"query": query}
    try:
        # (SỬA) Gửi đến endpoint API mới
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location-api", data=payload)
        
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
@gateway.get("/bff/groups")
def bff_get_groups(
    # (MỚI) Thêm tham số Query để nhận từ Frontend
    filter_gender: Optional[str] = Query(None), 
    current_user: dict = Depends(get_current_user)
):
    
    # (MỚI) Chuẩn bị params để gửi đi
    params = {}
    if filter_gender:
        params['filter_gender'] = filter_gender

    try:
        # (SỬA) Gửi params đến Itinerary Service
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups", params=params)
        
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    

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
            # (SỬA) Chuyển hướng về trang groups nếu không tìm thấy
            if res.status_code == 404:
                return JSONResponse(status_code=404, content={"detail": "Không tìm thấy nhóm"})
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

# === (MỚI) API CHO AUTOSUGGEST (Bị thiếu) ===
@gateway.post("/bff/autosuggest")
def bff_autosuggest(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user) # Xác thực người dùng
):
    print(f"Gateway: User '{current_user['username']}' đang autosuggest: {query}")
    try:
        # Chuyển tiếp yêu cầu đến Map Service (port 8003)
        res = requests.post(
            f"{MAP_SERVICE}/map/autosuggest", 
            json={"query": query}
        )
        
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        
        return res.json()
        
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Map service (8003) không hoạt động.")
    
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
    
# === (MỚI) API 14: UC12 - Admin lấy danh sách địa điểm chờ duyệt ===
@gateway.get("/bff/admin/pending-locations", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_locations(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách chờ duyệt.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-locations",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 15: UC12 - Admin duyệt/từ chối địa điểm ===
@gateway.post("/bff/admin/review-location", dependencies=[Depends(get_moderator_user)])
def bff_review_location(
    payload: ReviewLocationPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang duyệt location: {payload.location_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-location",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    
# === (MỚI) API 17: UC13 - Admin lấy danh sách bình luận bị báo cáo ===
@gateway.get("/bff/admin/pending-comments", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_comment_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách báo cáo bình luận.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-comments",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 18: UC13 - Admin xử lý báo cáo bình luận ===
@gateway.post("/bff/admin/review-comment", dependencies=[Depends(get_moderator_user)])
def bff_review_comment(
    payload: ReviewCommentPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý báo cáo: {payload.report_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-comment",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 19: UC14 - Người dùng báo cáo Nhóm/Thành viên ===
@gateway.post("/bff/reports/create")
def bff_create_report(
    payload: ReportPayload,
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang gửi báo cáo (type: {payload.report_type}).")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/reports/create",
            params={'reporter_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 20: UC14 - Admin lấy danh sách báo cáo Nhóm/User ===
@gateway.get("/bff/admin/pending-group-reports", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_group_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách báo cáo nhóm.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-group-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 21: UC14 - Admin xử lý báo cáo Nhóm/User ===
@gateway.post("/bff/admin/review-group-report", dependencies=[Depends(get_moderator_user)])
def bff_review_group_report(
    payload: ReviewGroupReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý báo cáo nhóm: {payload.report_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-group-report",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    
# === (MỚI) API 22: UC11 - Admin lấy danh sách báo cáo Địa điểm ===
@gateway.get("/bff/admin/pending-location-reports", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_location_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách báo cáo địa điểm.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-location-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 23: UC11 - Admin xử lý báo cáo Địa điểm ===
@gateway.post("/bff/admin/review-location-report", dependencies=[Depends(get_moderator_user)])
def bff_review_location_report(
    payload: ReviewLocationReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý báo cáo địa điểm: {payload.report_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-location-report",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 24: UC10 - Lấy thông tin 1 địa điểm (cho Contributor) ===
@gateway.get("/bff/locations/{location_id}", dependencies=[Depends(get_contributor_user)])
def bff_get_location_details(location_id: int, current_user: dict = Depends(get_contributor_user)):
    print(f"Gateway: Contributor '{current_user['username']}' đang lấy chi tiết location {location_id}.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/locations/{location_id}"
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 25: UC10 - Contributor gửi đề xuất chỉnh sửa ===
@gateway.post("/bff/destinations/suggest-edit", dependencies=[Depends(get_contributor_user)])
def bff_suggest_location_edit(
    payload: SuggestEditPayload,
    current_user: dict = Depends(get_contributor_user)
):
    print(f"Gateway: Contributor '{current_user['username']}' đang đề xuất sửa location {payload.location_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/destinations/suggest-edit",
            params={'suggester_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    
# === (MỚI) API 24: UC10 - Admin lấy danh sách đề xuất chỉnh sửa ===
@gateway.get("/bff/admin/pending-edit-suggestions", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_edit_suggestions(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách đề xuất sửa.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-edit-suggestions",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 25: UC10 - Admin xử lý đề xuất chỉnh sửa ===
@gateway.post("/bff/admin/review-edit-suggestion", dependencies=[Depends(get_moderator_user)])
def bff_review_edit_suggestion(
    payload: ReviewEditSuggestionPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý đề xuất: {payload.suggestion_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-edit-suggestion",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    
# === (MỚI) API 26: UC15 - Admin lấy danh sách gợi ý Contributor ===
@gateway.get("/bff/admin/suggested-contributors", dependencies=[Depends(get_moderator_user)])
def bff_get_suggested_contributors(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách gợi ý.")
    try:
        res = requests.get(
            f"{AUTH_SERVICE}/auth/admin/suggested-contributors",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

# === (MỚI) API 27: UC15 - Admin cập nhật Role ===
@gateway.post("/bff/admin/update-role", dependencies=[Depends(get_moderator_user)])
def bff_update_user_role(
    payload: UpdateRolePayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang cập nhật role cho user: {payload.user_id}")
    try:
        res = requests.post(
            f"{AUTH_SERVICE}/auth/admin/update-role",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

# === (MỚI) API 28: UC08 - Chủ nhóm Bắt đầu hành trình ===
@gateway.post("/bff/groups/start")
def bff_start_group(
    payload: GroupActionPayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/groups/start",
            params={'owner_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 29: UC08 - Chủ nhóm Kết thúc hành trình ===
@gateway.post("/bff/groups/close")
def bff_close_group(
    payload: GroupActionPayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/groups/close",
            params={'owner_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# === (MỚI) API 30: UC08 - Chủ nhóm Hủy nhóm ===
@gateway.post("/bff/groups/delete")
def bff_delete_group(
    payload: GroupActionPayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/groups/delete",
            params={'owner_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    
    
    # === (MỚI) Pydantic model cho gửi tin nhắn nhóm ===
class SendGroupMessagePayload(BaseModel):
    message: str

# ==============================================================
# 1. LẤY TIN NHẮN NHÓM (polling) – /bff/groups/{group_id}/messages
# ==============================================================
@gateway.get("/bff/groups/{group_id}/messages")
def bff_get_group_messages(
    group_id: int,
    after: Optional[int] = Query(0),  # Lấy tin nhắn mới hơn id này
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' (ID: {current_user['id']}) đang lấy tin nhắn nhóm {group_id} (after={after})")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/groups/{group_id}/messages",
            params={
                'user_id': current_user['id'],
                'after': after
            }
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")


# ==============================================================
# 2. GỬI TIN NHẮN MỚI TRONG NHÓM
# ==============================================================
@gateway.post("/bff/groups/{group_id}/messages")
def bff_send_group_message(
    group_id: int,
    payload: SendGroupMessagePayload,
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' (ID: {current_user['id']}) gửi tin nhắn trong nhóm {group_id}")
    
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Tin nhắn không được để trống.")
    if len(payload.message) > 500:
        raise HTTPException(status_code=400, detail="Tin nhắn tối đa 500 ký tự.")
    
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/groups/{group_id}/messages",
            params={'user_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")