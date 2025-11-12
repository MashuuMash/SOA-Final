from fastapi import FastAPI, Form, HTTPException, Body, Query
from pydantic import BaseModel
from typing import List, Optional
import mysql.connector
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import decimal
import json
import random
import math
import requests
from datetime import datetime

# --- Pydantic Models (MỚI) ---
# Model cho việc nhận dữ liệu (Request)
class LocationInItinerary(BaseModel):
    location_id: int
    order_index: int

class CreateItineraryRequest(BaseModel):
    user_id: int 
    name: str
    description: Optional[str] = None
    is_public: bool = False
    locations: List[LocationInItinerary]

class SaveFavoriteRequest(BaseModel):
    user_id: int
    itinerary_id: int

class PostCommentRequest(BaseModel):
    user_id: int
    itinerary_id: int
    content: str

# Model cho việc trả dữ liệu (Response)
class LocationDetail(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    latitude: decimal.Decimal
    longitude: decimal.Decimal
    estimated_cost: decimal.Decimal
    estimated_duration_hours: decimal.Decimal
    category: str
    order_index: int

class CommentDetail(BaseModel):
    id: int
    content: str
    author_name: str
    created_at: datetime

class ItineraryInfo(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    author_name: str
    is_saved_by_user: bool

class FullItineraryDetails(BaseModel):
    info: ItineraryInfo
    locations: List[LocationDetail]
    comments: List[CommentDetail]


# --- Khởi tạo Service ---
itinerary_app = FastAPI(title="Itinerary Service")
itinerary_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAP_SERVICE_URL = "http://127.0.0.1:8003" # Port 8003 cho Map

# --- Kết nối CSDL ---
def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost", user="root", password="", database="travel_db" #
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Lỗi kết nối CSDL: {err}")
        return None

# --- Helpers (Chỉnh sửa để xử lý datetime) ---
def json_converter(o):
    if isinstance(o, decimal.Decimal):
        return float(o)
    if isinstance(o, datetime):
        return o.isoformat() # Convert datetime sang string
    raise TypeError

def convert_to_json(data):
    # Dùng Pydantic model để parse (đảm bảo cấu trúc) rồi convert
    # Điều này an toàn hơn json.dumps thủ công
    if isinstance(data, list):
        return [item.model_dump() for item in data]
    return data.model_dump()

def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371
    lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# --- ENDPOINT 1 - Suggest Itinerary ---
@itinerary_app.post("/itinerary/suggest")
def suggest_itinerary(duration: float = Form(...), budget: float = Form(...)):
    print(f"ItineraryService (8004): Nhận yêu cầu: duration={duration}, budget={budget}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT id, name, description, latitude, longitude, 
               estimated_cost, estimated_duration_hours, category
        FROM locations
        WHERE 
            estimated_duration_hours <= %s
            AND estimated_cost <= %s
            AND status = 'active'
    """
    try:
        cursor.execute(query, (duration, budget))
        all_locations = cursor.fetchall()
        if len(all_locations) < 2:
             raise HTTPException(
                 status_code=404, 
                 detail="Không tìm thấy đủ địa điểm phù hợp với thời gian và ngân sách của bạn."
            )
        anchor_point = random.choice(all_locations)
        distances = []
        for loc in all_locations:
            if loc['id'] == anchor_point['id']: continue
            dist = calculate_haversine_distance(
                float(anchor_point['latitude']), float(anchor_point['longitude']),
                float(loc['latitude']), float(loc['longitude'])
            )
            distances.append((loc, dist))
        distances.sort(key=lambda x: x[1])
        final_locations = [anchor_point]
        for i in range(min(3, len(distances))):
            final_locations.append(distances[i][0])
        # Sử dụng converter mới
        return JSONResponse(content=json.loads(json.dumps(final_locations, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 2: UC05/UC06 - Create Itinerary (Không đổi) ---
@itinerary_app.post("/itinerary/create")
def create_itinerary(request: CreateItineraryRequest):
    print(f"ItineraryService (8004): Nhận yêu cầu tạo lộ trình cho user_id={request.user_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    try:
        conn.start_transaction()
        query_itinerary = """
            INSERT INTO itineraries (user_id, name, description, is_public)
            VALUES (%s, %s, %s, %s)
        """ #
        cursor.execute(query_itinerary, (
            request.user_id, request.name, request.description, request.is_public
        ))
        new_itinerary_id = cursor.lastrowid
        
        if request.locations:
            query_locations = """
                INSERT INTO itinerary_locations (itinerary_id, location_id, order_index)
                VALUES (%s, %s, %s)
            """ #
            locations_data = [
                (new_itinerary_id, loc.location_id, loc.order_index) 
                for loc in request.locations
            ]
            cursor.executemany(query_locations, locations_data)
        
        conn.commit()
        print(f"ItineraryService: Đã tạo thành công lộ trình ID: {new_itinerary_id}")
        return {"status": "success", "itinerary_id": new_itinerary_id}
    except mysql.connector.Error as err:
        conn.rollback() 
        print(f"Lỗi khi tạo lộ trình: {err}")
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL khi tạo lộ trình: {err}")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 3: UC03 (Trang chủ) - Get Public Itineraries (Không đổi) ---
@itinerary_app.post("/itinerary/get-public")
def get_public_itineraries(query: Optional[str] = Form(None)):
    print(f"ItineraryService (8004): Nhận yêu cầu lấy lộ trình công khai, query={query}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        base_query = """
            SELECT 
                i.id, i.name, i.description, i.total_budget, i.total_duration_hours,
                u.fullname AS author_name 
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            WHERE i.is_public = 1
        """ #
        params = []
        if query:
            base_query += " AND i.name LIKE %s"
            params.append(f"%{query}%")
        base_query += " ORDER BY i.created_at DESC LIMIT 20"
        cursor.execute(base_query, params)
        itineraries = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(itineraries, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 4: UC05 (Trang tạo) - Find Location (Tạm thời bị lỗi Billing) ---
@itinerary_app.post("/itinerary/find-location")
def find_location(query: str = Form(...)):
    # (Hàm này vẫn ở đây, nhưng chúng ta biết nó đang bị lỗi Billing)
    print(f"ItineraryService (8004): Nhận yêu cầu tìm địa điểm: query={query}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        search_query = f"%{query}%"
        query_db = """
            SELECT id, name, description, latitude, longitude, 
                   estimated_cost, estimated_duration_hours, category
            FROM locations
            WHERE name LIKE %s AND status = 'active'
            LIMIT 5
        """ #
        cursor.execute(query_db, (search_query,))
        locations_from_db = cursor.fetchall()
        if locations_from_db:
            print("Cache Hit: Tìm thấy địa điểm trong CSDL.")
            return JSONResponse(content=json.loads(json.dumps(locations_from_db, default=json_converter)))
        print("Cache Miss: Không tìm thấy. Đang gọi Map Service (Port 8003)...")
        try:
            res = requests.post(f"{MAP_SERVICE_URL}/map/places-search", json={"query": query} ) #
            if res.status_code != 200:
                raise HTTPException(status_code=404, detail=f"Không tìm thấy địa điểm '{query}' từ Google.")
            place_data = res.json() 
            query_insert = """
                INSERT INTO locations 
                (name, description, latitude, longitude, google_place_id, 
                 estimated_cost, estimated_duration_hours, category, status)
                VALUES (%s, %s, %s, %s, %s, 0, 1, 'other', 'active')
                ON DUPLICATE KEY UPDATE name=VALUES(name)
            """ #
            cursor.execute(query_insert, (
                place_data['name'], place_data.get('formatted_address', 'Địa điểm từ Google Maps'),
                place_data['location']['lat'], place_data['location']['lng'], place_data['place_id']
            ))
            conn.commit()
            print(f"Cache Miss: Đã lưu/cập nhật địa điểm '{place_data['name']}' vào CSDL.")
            cursor.execute(query_db, (f"%{place_data['name']}%",))
            new_location = cursor.fetchall()
            return JSONResponse(content=json.loads(json.dumps(new_location, default=json_converter)))
        except requests.ConnectionError:
            raise HTTPException(status_code=503, detail="Không thể kết nối đến Map Service (Port 8003).")
        except HTTPException as e:
            raise e 
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) ENDPOINT 5: UC07 - Get Itinerary Details ===
@itinerary_app.get("/itinerary/details/{itinerary_id}", response_model=FullItineraryDetails)
def get_itinerary_details(itinerary_id: int, user_id: int = Query(...)):
    """
    Lấy toàn bộ chi tiết của một lộ trình, bao gồm địa điểm và bình luận.
   
    """
    print(f"ItineraryService (8004): Nhận yêu cầu chi tiết cho ID: {itinerary_id}, User: {user_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # 1. Lấy thông tin chính của Lộ trình (JOIN với users để lấy tên tác giả)
        query_info = """
            SELECT i.id, i.name, i.description, u.fullname AS author_name
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            WHERE i.id = %s
        """ #
        cursor.execute(query_info, (itinerary_id,))
        info = cursor.fetchone()
        if not info:
            raise HTTPException(status_code=404, detail="Không tìm thấy lộ trình.")

        # 2. Lấy danh sách Địa điểm (JOIN với locations)
        query_locs = """
            SELECT loc.*, il.order_index
            FROM itinerary_locations il
            JOIN locations loc ON il.location_id = loc.id
            WHERE il.itinerary_id = %s
            ORDER BY il.order_index ASC
        """ #
        cursor.execute(query_locs, (itinerary_id,))
        locations = cursor.fetchall()

        # 3. Lấy danh sách Bình luận (JOIN với users)
        query_comments = """
            SELECT c.id, c.content, c.created_at, u.fullname AS author_name
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.itinerary_id = %s AND c.status = 'visible'
            ORDER BY c.created_at DESC
        """ #
        cursor.execute(query_comments, (itinerary_id,))
        comments = cursor.fetchall()

        # 4. Kiểm tra xem user này đã lưu lộ trình chưa
        query_saved = "SELECT 1 FROM saved_itineraries WHERE user_id = %s AND itinerary_id = %s" #
        cursor.execute(query_saved, (user_id, itinerary_id))
        is_saved = cursor.fetchone() is not None

        # 5. Tạo response
        response_data = {
            "info": {**info, "is_saved_by_user": is_saved},
            "locations": locations,
            "comments": comments
        }
        
        # Dùng Pydantic model để xác thực và convert
        return JSONResponse(content=json.loads(json.dumps(FullItineraryDetails(**response_data).model_dump(), default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn chi tiết: {err}")
        raise HTTPException(status_code=500, detail="Lỗi CSDL khi lấy chi tiết.")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) ENDPOINT 6: UC07 - Save to Favorites ===
@itinerary_app.post("/itinerary/save-favorite")
def save_favorite(request: SaveFavoriteRequest):
    """
    Lưu một lộ trình vào danh sách yêu thích của user.
   
    """
    print(f"ItineraryService (8004): User {request.user_id} lưu lộ trình {request.itinerary_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        # ON DUPLICATE KEY UPDATE để tránh lỗi nếu đã lưu
        query = """
            INSERT INTO saved_itineraries (user_id, itinerary_id)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE user_id=user_id
        """ #
        cursor.execute(query, (request.user_id, request.itinerary_id))
        conn.commit()
        return {"status": "success", "message": "Đã lưu vào yêu thích."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) ENDPOINT 7: UC07 - Post a Comment ===
@itinerary_app.post("/itinerary/post-comment")
def post_comment(request: PostCommentRequest):
    """
    Đăng một bình luận mới vào lộ trình.
   
    """
    print(f"ItineraryService (8004): User {request.user_id} bình luận lộ trình {request.itinerary_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()

    try:
        query = """
            INSERT INTO comments (user_id, itinerary_id, content, status)
            VALUES (%s, %s, %s, 'visible')
        """ #
        cursor.execute(query, (request.user_id, request.itinerary_id, request.content))
        conn.commit()
        return {"status": "success", "message": "Đã đăng bình luận."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 3: Lấy các lộ trình đã lưu (cho trang edit_profile.js) ===
@itinerary_app.get("/itinerary/get-saved-itineraries")
def get_my_saved_itineraries(user_id: int = Query(...)):
    print(f"ItineraryService (8004): User {user_id} đang lấy danh sách đã lưu.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Join 3 bảng: saved_itineraries -> itineraries -> users (để lấy tên tác giả)
        query = """
            SELECT 
                i.id, i.name, i.description,
                u.fullname AS author_name 
            FROM saved_itineraries si
            JOIN itineraries i ON si.itinerary_id = i.id
            JOIN users u ON i.user_id = u.id
            WHERE si.user_id = %s
            ORDER BY si.id DESC
        """
        cursor.execute(query, (user_id,))
        itineraries = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(itineraries, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 5: Lấy các lộ trình ĐÃ TẠO của 1 user (cho trang profile.js) ===
@itinerary_app.get("/itinerary/user-created-itineraries/{username}")
def get_user_created_itineraries(username: str, viewer_id: int = Query(...)):
    print(f"ItineraryService (8004): User {viewer_id} đang xem lộ trình của {username}.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # 1. Tìm owner_id từ username
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        owner = cursor.fetchone()
        if not owner:
            raise HTTPException(status_code=404, detail="Không tìm thấy người dùng này.")
        owner_id = owner['id']
        
        # 2. Kiểm tra xem người xem (viewer) có phải là chủ (owner) không
        is_viewing_self = (owner_id == viewer_id)
        
        # 3. Xây dựng câu query
        base_query = """
            SELECT id, name, description, is_public, created_at
            FROM itineraries
            WHERE user_id = %s
        """
        params = [owner_id]
        
        if not is_viewing_self:
            # Nếu là người lạ xem, chỉ hiện các lộ trình public
            base_query += " AND is_public = 1"
        
        base_query += " ORDER BY created_at DESC"
        
        cursor.execute(base_query, params)
        itineraries = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(itineraries, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()