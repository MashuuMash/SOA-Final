from fastapi import FastAPI, Form, Depends, HTTPException, Query, status, Request
from typing import Optional, List, Dict
from enum import Enum
import requests
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel 

# --- Pydantic Models ---
class SaveFavoritePayload(BaseModel):
    itinerary_id: int

class PostReviewPayload(BaseModel):
    itinerary_id: int
    content: str
    rating: int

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

class AddDestinationPayload(BaseModel):
    name: str
    description: Optional[str] = None
    address: str
    category: str
    estimated_cost: float
    estimated_duration_hours: float

class ReviewLocationPayload(BaseModel):
    location_id: int
    action: str

class ReviewReviewPayload(BaseModel):
    report_id: int
    review_id: int
    action: str

class ReportPayload(BaseModel):
    report_type: str
    reason: str
    group_id: Optional[int] = None
    reported_user_id: Optional[int] = None
    location_id: Optional[int] = None
    itinerary_id: Optional[int] = None
    reported_review_id: Optional[int] = None

class ReviewGroupReportPayload(BaseModel):
    report_id: int
    group_id: int
    action: str

class ReviewLocationReportPayload(BaseModel):
    report_id: int
    location_id: int
    action: str

class GroupActionPayload(BaseModel):
    group_id: int

class SendGroupMessagePayload(BaseModel):
    message: str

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

# --- Authentication Dependencies ---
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
        role: str = payload.get("role")
        
        if username is None or user_id is None or role is None:
            raise credentials_exception
        return {"username": username, "id": user_id, "email": payload.get("email"), "role": role}
        
    except JWTError as e:
        print(f"JWT Error: {e}")
        raise credentials_exception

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

# --- Các API Authentication ---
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
    data = { "fullname": fullname, "username": username, "email": email, "password": password }
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/register", data=data)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service is unreachable.")

# --- Các API Lộ trình (Itinerary) ---
@gateway.post("/bff/suggest-itinerary")
def bff_suggest_itinerary(
    duration: float = Form(...),
    budget: float = Form(...),
    current_user: dict = Depends(get_current_user)
):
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
    payload = await request.json()
    payload['user_id'] = current_user['id']
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/create", json=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/get-public-itineraries")
def bff_get_public_itineraries(
    query: Optional[str] = Form(None),
    duration: Optional[float] = Form(None),
    budget: Optional[float] = Form(None),
    page: int = Form(1),
    current_user: dict = Depends(get_current_user)
):
    # Tạo payload với TẤT CẢ parameters, kể cả None
    payload = {
        'page': page  # Luôn có page
    }
    
    # Thêm các parameters không phải None
    if query is not None:
        payload['query'] = query
    if duration is not None:
        payload['duration'] = str(duration)  # Chuyển sang string để tránh lỗi type
    if budget is not None:
        payload['budget'] = str(budget)      # Chuyển sang string để tránh lỗi type
    
    print(f"🎯 GATEWAY FORWARDING - payload: {payload}")
    
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/get-public", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- API Tìm kiếm Địa điểm ---
@gateway.post("/bff/get-public-itineraries")
def bff_get_public_itineraries(
    query: Optional[str] = Form(None),
    duration: Optional[float] = Form(None),
    budget: Optional[float] = Form(None),
    page: int = Form(1),
    current_user: dict = Depends(get_current_user)
):

    payload = {
        "page": page 
    }
    
    if query: 
        payload['query'] = query
    if duration is not None: 
        payload['duration'] = duration
    if budget is not None: 
        payload['budget'] = budget

    try:
        # Gửi đầy đủ payload sang Itinerary Service
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/get-public", data=payload)
        
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/find-location-db")
def bff_find_location_db(
    query: str = Form(...),
    category: Optional[str] = Form(None),
    max_cost: Optional[float] = Form(None),
    max_duration: Optional[float] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang tìm CSDL: {query}")
    
    # Đóng gói dữ liệu để gửi sang Itinerary Service
    payload = { "query": query }
    
    if category: 
        payload["category"] = category
    if max_cost is not None: 
        payload["max_cost"] = max_cost
    if max_duration is not None: 
        payload["max_duration"] = max_duration

    try:
        # Gọi sang Itinerary Service (đã có endpoint này ở itinerary_service.py)
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location-db", data=payload)
        
        if res.status_code != 200:
            # Nếu Service trả về lỗi, Gateway ném lỗi đó về Frontend
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
            
        return res.json()
        
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")
    
@gateway.post("/bff/find-location-api")
def bff_find_location_api(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang tìm API (Map4D): {query}")
    payload = {"query": query}
    try:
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
    json_payload = {"user_id": current_user['id'], "itinerary_id": payload.itinerary_id}
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/save-favorite", json=json_payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/post-review") # Đổi tên endpoint
async def bff_post_review(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    form = await request.form()
    
    # Chuẩn bị data gửi đi
    # Lưu ý: requests của Python gửi files hơi khác một chút
    files = []
    data = {
        "user_id": current_user['id'],
        "itinerary_id": form.get("itinerary_id"),
        "content": form.get("content"),
        "rating": form.get("rating")
    }
    
    # Lấy danh sách file từ form
    uploaded_files = form.getlist("images")
    
    # Chuyển đổi để gửi qua requests
    files_to_send = []
    for file in uploaded_files:
        if file.filename:
            # (Tên field, (Tên file, Content, Content-Type))
            files_to_send.append(
                ("images", (file.filename, await file.read(), file.content_type))
            )
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/post-review", 
            data=data, 
            files=files_to_send
        )
        if res.status_code != 200:
             # Trả về lỗi từ service
             try:
                 detail = res.json().get("detail")
             except:
                 detail = f"Error {res.status_code}"
             raise HTTPException(status_code=res.status_code, detail=detail)
             
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

# --- Các API Profile ---
@gateway.get("/bff/profile")
def bff_get_my_profile(current_user: dict = Depends(get_current_user)):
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
    try:
        res = requests.post(f"{AUTH_SERVICE}/auth/profile", params={'user_id': current_user['id']}, json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@gateway.get("/bff/get-saved-itineraries")
def bff_get_my_saved_itineraries(current_user: dict = Depends(get_current_user)):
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
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/user-created-itineraries/{username}", params={'viewer_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- Các API Nhóm (Groups) ---
@gateway.post("/bff/groups/create")
def bff_create_group_from_modal(
    payload: CreateGroupPayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/create", params={'owner_id': current_user['id']}, json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.get("/bff/groups")
def bff_get_groups(
    filter_gender: Optional[str] = Query(None), 
    current_user: dict = Depends(get_current_user)
):
    params = {}
    if filter_gender:
        params['filter_gender'] = filter_gender

    try:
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
            if res.status_code == 404:
                return JSONResponse(status_code=404, content={"detail": "Không tìm thấy nhóm"})
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

# --- API Autosuggest ---
@gateway.post("/bff/autosuggest")
def bff_autosuggest(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang autosuggest: {query}")
    try:
        res = requests.post(f"{MAP_SERVICE}/map/autosuggest", json={"query": query})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Map service (8003) không hoạt động.")

# --- API Geocode ---
@gateway.post("/bff/geocode")
def bff_geocode(
    address: str = Form(...),
    current_user: dict = Depends(get_contributor_user)
):
    print(f"Gateway: Contributor '{current_user['username']}' đang geocode địa chỉ: {address}")
    try:
        res = requests.post(f"{MAP_SERVICE}/map/geocode", json={"address": address})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Map service (8003) không hoạt động.")

# --- API Báo cáo (Reports) ---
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

# --- API Moderation ---
@gateway.get("/bff/admin/all-reports", dependencies=[Depends(get_moderator_user)])
def bff_get_all_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Moderator '{current_user['username']}' đang lấy tất cả báo cáo.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/all-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.get("/bff/admin/pending-group-reports", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_group_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Moderator '{current_user['username']}' đang lấy báo cáo nhóm.")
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

@gateway.post("/bff/admin/review-group-report", dependencies=[Depends(get_moderator_user)])
def bff_review_group_report(
    payload: ReviewGroupReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Moderator '{current_user['username']}' đang xử lý báo cáo nhóm: {payload.report_id}")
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

@gateway.get("/bff/admin/pending-itinerary-reports", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_itinerary_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Moderator '{current_user['username']}' đang lấy báo cáo lộ trình.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-itinerary-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.post("/bff/admin/review-itinerary-report", dependencies=[Depends(get_moderator_user)])
def bff_review_itinerary_report(
    payload: dict,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Moderator '{current_user['username']}' đang xử lý báo cáo lộ trình: {payload.get('report_id')}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-itinerary-report",
            params={'admin_id': current_user['id']},
            json=payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@gateway.get("/bff/admin/pending-comments", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_comment_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Moderator '{current_user['username']}' đang lấy báo cáo bình luận.")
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

@gateway.post("/bff/admin/review-comment", dependencies=[Depends(get_moderator_user)])
def bff_review_comment(
    payload: ReviewReviewPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Moderator '{current_user['username']}' đang xử lý báo cáo: {payload.report_id}")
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

@gateway.get("/bff/admin/pending-location-reports", dependencies=[Depends(get_moderator_user)])
def bff_get_pending_location_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Moderator '{current_user['username']}' đang lấy báo cáo địa điểm.")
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

@gateway.post("/bff/admin/review-location-report", dependencies=[Depends(get_moderator_user)])
def bff_review_location_report(
    payload: ReviewLocationReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Moderator '{current_user['username']}' đang xử lý báo cáo địa điểm: {payload.report_id}")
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

# --- API Quản lý Nhóm ---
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

# --- API Chat Nhóm ---
@gateway.get("/bff/groups/{group_id}/messages")
def bff_get_group_messages(
    group_id: int,
    after: Optional[int] = Query(0),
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

# Thêm vào phần Authentication Routes
@gateway.post("/bff/forgot-password")
def bff_forgot_password(email: str = Form(...)):
    try:
        # Gọi sang Auth Service
        res = requests.post(f"{AUTH_SERVICE}/auth/forgot-password", data={"email": email})
        
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
            
        return res.json()
        
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service không phản hồi.")

# Thêm vào phần Authentication Routes

@gateway.post("/bff/reset-password")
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