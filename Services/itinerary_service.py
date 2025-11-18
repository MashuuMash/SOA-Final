from fastapi import FastAPI, Form, HTTPException, Body, Query, Depends
from pydantic import BaseModel
from typing import List, Optional
from enum import Enum 
import mysql.connector
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import decimal
import json
import random
import math
import requests
from datetime import datetime

# --- Pydantic Models ---

class GenderFilter(str, Enum):
    any = "any"
    male = "male"
    female = "female"

class LocationInItinerary(BaseModel):
    location_id: int
    order_index: int
    custom_cost: Optional[float] = None       
    custom_duration_hours: Optional[float] = None 
    custom_category: Optional[str] = None

class CreateItineraryRequest(BaseModel):
    user_id: int 
    name: str
    description: Optional[str] = None
    is_public: bool = False
    locations: List[LocationInItinerary]

class CreateGroupRequest(BaseModel):
    group_name: str
    description: Optional[str] = None
    itinerary_id: Optional[int] = None
    filter_min_age: int = 18
    filter_gender: GenderFilter = GenderFilter.any
    filter_interests: Optional[str] = None
    filter_languages: Optional[str] = None

class SaveFavoriteRequest(BaseModel):
    user_id: int
    itinerary_id: int

class PostCommentRequest(BaseModel):
    user_id: int
    itinerary_id: int
    content: str

class AddDestinationRequest(BaseModel):
    name: str
    description: Optional[str] = None
    address: str
    category: str
    estimated_cost: float
    estimated_duration_hours: float
    latitude: float
    longitude: float

class ReviewLocationRequest(BaseModel):
    location_id: int
    action: str 

class ReportCommentRequest(BaseModel):
    comment_id: int
    reason: str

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
    author_username: str 
    created_at: datetime

class ItineraryInfo(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    author_name: str
    author_username: str 
    is_saved_by_user: bool

class FullItineraryDetails(BaseModel):
    info: ItineraryInfo
    locations: List[LocationDetail]
    comments: List[CommentDetail]

class ReviewCommentRequest(BaseModel):
    report_id: int
    comment_id: int
    action: str

class ReportPayload(BaseModel):
    report_type: str  # 'location', 'group', 'user', 'comment', 'itinerary'
    reason: str
    group_id: Optional[int] = None
    reported_user_id: Optional[int] = None
    location_id: Optional[int] = None
    itinerary_id: Optional[int] = None
    reported_comment_id: Optional[int] = None

class ReviewGroupReportPayload(BaseModel):
    report_id: int
    group_id: int
    action: str

class ReviewLocationReportPayload(BaseModel):
    report_id: int
    location_id: int
    action: str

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

class GroupActionPayload(BaseModel):
    group_id: int

class ReviewEditSuggestionPayload(BaseModel):
    suggestion_id: int
    location_id: int
    action: str

class SendMessagePayload(BaseModel):
    message: str

class PostReviewRequest(BaseModel):
    user_id: int
    itinerary_id: int
    content: str
    rating: int

class ReportReviewRequest(BaseModel):
    review_id: int
    reason: str

class ReviewReviewRequest(BaseModel):
    report_id: int
    review_id: int
    action: str
# --- Khởi tạo Service ---
itinerary_app = FastAPI(title="Itinerary Service")
itinerary_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAP_SERVICE_URL = "http://127.0.0.1:8003" 

# --- Kết nối CSDL ---
def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost", user="root", password="", database="travel_db" 
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Lỗi kết nối CSDL: {err}")
        return None

# --- Helpers ---
def json_converter(o):
    if isinstance(o, decimal.Decimal):
        return float(o)
    if isinstance(o, datetime):
        return o.isoformat() 
    raise TypeError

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
        return JSONResponse(content=json.loads(json.dumps(final_locations, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 2: Create Itinerary ---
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
        """ 
        cursor.execute(query_itinerary, (
            request.user_id, request.name, request.description, request.is_public
        ))
        new_itinerary_id = cursor.lastrowid
        
        if request.locations:
            query_locations = """
            INSERT INTO itinerary_locations (itinerary_id, location_id, order_index, 
                                             custom_cost, custom_duration_hours, custom_category)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            locations_data = [
            (new_itinerary_id, loc.location_id, loc.order_index, 
             loc.custom_cost, loc.custom_duration_hours, loc.custom_category) 
            for loc in request.locations
            ]
            cursor.executemany(query_locations, locations_data)
        
        total_cost = 0
        total_duration = 0
        
        # Lấy dữ liệu từ request (đã được Pydantic parse)
        for loc in request.locations:
            # Dùng giá trị custom mà user đã nhập
            if loc.custom_cost is not None:
                total_cost += loc.custom_cost
            if loc.custom_duration_hours is not None:
                total_duration += loc.custom_duration_hours
        
        # Cập nhật lại bảng 'itineraries' với tổng số vừa tính
        query_update_totals = """
            UPDATE itineraries
            SET total_budget = %s, total_duration_hours = %s
            WHERE id = %s
        """
        cursor.execute(query_update_totals, (total_cost, total_duration, new_itinerary_id))

        conn.commit() # (Dòng 235)
        print(f"ItineraryService: Đã tạo thành công lộ trình ID: {new_itinerary_id} và cập nhật tổng chi phí/thời gian.")
        return {"status": "success", "itinerary_id": new_itinerary_id}
    except mysql.connector.Error as err:
        conn.rollback() 
        print(f"Lỗi khi tạo lộ trình: {err}")
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL khi tạo lộ trình: {err}")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 3: Get Public Itineraries ---
@itinerary_app.post("/itinerary/get-public")
def get_public_itineraries(
    query: Optional[str] = Form(None),
    duration: Optional[str] = Form(None),  # Nhận string rồi convert
    budget: Optional[str] = Form(None),    # Nhận string rồi convert  
    page: int = Form(1)
):
    # Convert string to float nếu có giá trị
    duration_float = float(duration) if duration and duration != "None" else None
    budget_float = float(budget) if budget and budget != "None" else None
    
    print(f"ItineraryService: query={query}, duration={duration_float}, budget={budget_float}, page={page}")
    
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    limit = 5 
    offset = (page - 1) * limit
    
    try:
        # SQL query với logic WHERE đúng
        base_query = """
            SELECT 
                i.id, i.name, i.description, 
                i.total_budget, i.total_duration_hours,
                u.fullname AS author_name,
                u.username AS author_username,
                COALESCE(AVG(r.rating), 0) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            LEFT JOIN reviews r ON i.id = r.itinerary_id AND r.status = 'visible'
            WHERE i.is_public = 1
                AND (%s IS NULL OR i.name LIKE %s)
                AND (%s IS NULL OR i.total_duration_hours <= %s)
                AND (%s IS NULL OR i.total_budget <= %s)
            GROUP BY i.id, i.name, i.description, i.total_budget, i.total_duration_hours, u.fullname, u.username
            ORDER BY i.created_at DESC 
            LIMIT %s OFFSET %s
        """
        
        # Chuẩn bị parameters
        params = [
            query, f"%{query}%" if query else None,  # For name search
            duration, duration,                      # For duration filter  
            budget, budget,                          # For budget filter
            limit, offset                            # For pagination
        ]
        
        print(f"Executing query with params: {params}")  # Debug
        
        cursor.execute(base_query, tuple(params))
        itineraries = cursor.fetchall()
        
        # Count query riêng biệt để tránh vấn đề GROUP BY
        count_query = """
            SELECT COUNT(*) as total 
            FROM itineraries i 
            WHERE i.is_public = 1
                AND (%s IS NULL OR i.name LIKE %s)
                AND (%s IS NULL OR i.total_duration_hours <= %s)
                AND (%s IS NULL OR i.total_budget <= %s)
        """
        count_params = [
            query, f"%{query}%" if query else None,
            duration, duration,
            budget, budget
        ]
        
        cursor.execute(count_query, tuple(count_params))
        total_items = cursor.fetchone()['total']
        total_pages = (total_items + limit - 1) // limit

        print(f"Found {len(itineraries)} itineraries, total pages: {total_pages}")  # Debug

        return JSONResponse(content={
            "itineraries": json.loads(json.dumps(itineraries, default=json_converter)),
            "total_pages": total_pages,
            "current_page": page
        })
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()
        
# --- (MỚI) ENDPOINT 4.A: CHỈ TÌM TRONG CSDL ---
@itinerary_app.post("/itinerary/find-location-db")
def find_location_db(
    query: str = Form(...),
    category: Optional[str] = Form(None),
    max_cost: Optional[float] = Form(None),
    max_duration: Optional[float] = Form(None)
):
    print(f"ItineraryService (8004): Nhận yêu cầu tìm CSDL: query={query}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        search_query = f"%{query}%"
        
        # (SỬA) Đã xóa điều kiện "AND status = 'active'"
        query_db = """
            SELECT id, name, description, image_url, latitude, longitude, 
                   estimated_cost, estimated_duration_hours, category
            FROM locations
            WHERE name LIKE %s
        """
        params = [search_query]
        
        if category:
            query_db += " AND category = %s"
            params.append(category)
        if max_cost is not None:
            query_db += " AND estimated_cost <= %s"
            params.append(max_cost)
        if max_duration is not None:
            query_db += " AND estimated_duration_hours <= %s"
            params.append(max_duration)
        
        query_db += " LIMIT 5"
        
        cursor.execute(query_db, tuple(params))
        locations_from_db = cursor.fetchall()
        
        print(f"Tìm thấy {len(locations_from_db)} kết quả từ CSDL.")
        return JSONResponse(content=json.loads(json.dumps(locations_from_db, default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- (SỬA) ENDPOINT 4.B: TÌM API (TỐI ƯU HÓA) ---
@itinerary_app.post("/itinerary/find-location-api")
def find_location_api(query: str = Form(...)):
    print(f"ItineraryService (8004): Nhận yêu cầu tìm API TỐI ƯU HÓA: query={query}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    
    try:
        # 1. Gọi Map Service (Port 8003)
        print("Đang gọi Map Service (Port 8003) endpoint /map/places-search...")
        res = requests.post(f"{MAP_SERVICE_URL}/map/places-search", json={"query": query} ) 
        
        if res.status_code != 200:
            if res.status_code == 404: return JSONResponse(content=[]) 
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail", "Lỗi từ Map Service"))
        
        places_data = res.json()
        if not places_data or len(places_data) == 0:
            return JSONResponse(content=[])

        print(f"Map Service trả về {len(places_data)} kết quả (tối đa 5).")

        place_ids_from_api = []
        place_summary_map = {} 
        
        for p in places_data:
            pid = p.get('place_id') or p['name']
            place_ids_from_api.append(pid)
            place_summary_map[pid] = p

        cursor_check = conn.cursor(dictionary=True)
        placeholders = ', '.join(['%s'] * len(place_ids_from_api))
        
        # (LƯU Ý) Câu query SELECT vẫn giữ nguyên
        query_check_db = f"SELECT * FROM locations WHERE google_place_id IN ({placeholders})"
        
        cursor_check.execute(query_check_db, tuple(place_ids_from_api))
        locations_in_db = cursor_check.fetchall()
        cursor_check.close()
        
        locations_to_return = list(locations_in_db) 
        
        place_ids_in_db = {loc['google_place_id'] for loc in locations_in_db}
        place_ids_to_fetch = [pid for pid in place_ids_from_api if pid not in place_ids_in_db]
        
        print(f"Đã tìm thấy {len(locations_in_db)} địa điểm trong CSDL (cache).")
        print(f"Cần fetch {len(place_ids_to_fetch)} địa điểm mới từ Place Detail.")

        if place_ids_to_fetch:
            insert_data_list = []
            
            # (SỬA QUAN TRỌNG) Đã xóa cột 'status' và giá trị 'active' khỏi câu lệnh INSERT
            query_insert = """
                INSERT INTO locations 
                (name, description, latitude, longitude, google_place_id, image_url,
                 estimated_cost, estimated_duration_hours, category)
                VALUES (%s, %s, %s, %s, %s, %s, 0, 1, 'other')
            """
            
            for pid in place_ids_to_fetch:
                place_summary = place_summary_map[pid]
                image_url = None
                description = place_summary.get('formatted_address', 'Địa điểm từ Map4D')

                try:
                    res_detail = requests.get(f"{MAP_SERVICE_URL}/map/place-detail/{pid}")
                    if res_detail.status_code == 200:
                        detail_data = res_detail.json()
                        image_url = detail_data.get('image_url')
                        if detail_data.get('description'):
                            description = detail_data['description']
                except Exception:
                    pass

                insert_data_list.append((
                    place_summary['name'], description,
                    place_summary['location']['lat'], place_summary['location']['lng'],
                    pid, image_url
                ))

            if insert_data_list:
                cursor_insert = conn.cursor()
                cursor_insert.executemany(query_insert, insert_data_list)
                conn.commit()
                cursor_insert.close()
                
                # Select lại dữ liệu vừa insert
                cursor_select_new = conn.cursor(dictionary=True)
                placeholders_new = ', '.join(['%s'] * len(place_ids_to_fetch))
                query_select_new = f"SELECT * FROM locations WHERE google_place_id IN ({placeholders_new})"
                cursor_select_new.execute(query_select_new, tuple(place_ids_to_fetch))
                
                newly_inserted_locations = cursor_select_new.fetchall()
                locations_to_return.extend(newly_inserted_locations)
                cursor_select_new.close()

        print(f"Trả về tổng cộng {len(locations_to_return)} địa điểm.")
        return JSONResponse(content=json.loads(json.dumps(locations_to_return, default=json_converter)))

    except requests.ConnectionError as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối Map Service: {e}")
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Lỗi CSDL: {err}")
        raise HTTPException(status_code=500, detail="Lỗi CSDL khi lưu địa điểm API.")
    finally:
        if conn and conn.is_connected():
            conn.close()
    
# --- ENDPOINT 5: Get Itinerary Details ---
@itinerary_app.get("/itinerary/details/{itinerary_id}", response_model=FullItineraryDetails)
def get_itinerary_details(itinerary_id: int, user_id: int = Query(...)):
    print(f"ItineraryService: Lấy chi tiết ID: {itinerary_id}")
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Lỗi kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # 1. Lấy thông tin cơ bản + Rating trung bình
        query_info = """
            SELECT 
                i.id, i.name, i.description, 
                u.fullname AS author_name, u.username AS author_username,
                COALESCE(AVG(r.rating), 0) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            LEFT JOIN reviews r ON i.id = r.itinerary_id AND r.status = 'visible'
            WHERE i.id = %s
            GROUP BY i.id
        """
        cursor.execute(query_info, (itinerary_id,))
        info = cursor.fetchone()
        if not info:
            raise HTTPException(status_code=404, detail="Không tìm thấy lộ trình.")

        # 2. Lấy địa điểm (Locations) - GIỮ NGUYÊN
        query_locs = """
            SELECT loc.*, il.order_index, il.custom_cost, il.custom_duration_hours
            FROM itinerary_locations il
            JOIN locations loc ON il.location_id = loc.id
            WHERE il.itinerary_id = %s
            ORDER BY il.order_index ASC
        """
        cursor.execute(query_locs, (itinerary_id,))
        locations = cursor.fetchall()

        # 3. (SỬA) Lấy danh sách Reviews (thay vì comments)
        query_reviews = """
            SELECT r.id, r.content, r.rating, r.created_at, 
                   u.fullname AS author_name,
                   u.username AS author_username,
                   u.avatar_url AS author_avatar
            FROM reviews r
            JOIN users u ON r.user_id = u.id
            WHERE r.itinerary_id = %s AND r.status = 'visible'
            ORDER BY r.created_at DESC
        """
        cursor.execute(query_reviews, (itinerary_id,))
        reviews = cursor.fetchall()

        # 4. Kiểm tra đã lưu (Giữ nguyên)
        query_saved = "SELECT 1 FROM saved_itineraries WHERE user_id = %s AND itinerary_id = %s"
        cursor.execute(query_saved, (user_id, itinerary_id))
        is_saved = cursor.fetchone() is not None

        response_data = {
            "info": {**info, "is_saved_by_user": is_saved},
            "locations": locations,
            "comments": reviews # Vẫn dùng key 'comments' để khớp với model Pydantic cũ (đỡ phải sửa nhiều)
        }
        return JSONResponse(content=json.loads(json.dumps(FullItineraryDetails(**response_data).model_dump(), default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi chi tiết: {err}")
        raise HTTPException(status_code=500, detail="Lỗi CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 6: Save to Favorites ---
@itinerary_app.post("/itinerary/save-favorite")
def save_favorite(request: SaveFavoriteRequest):
    print(f"ItineraryService (8004): User {request.user_id} lưu lộ trình {request.itinerary_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        query = """
            INSERT INTO saved_itineraries (user_id, itinerary_id)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE user_id=user_id
        """ 
        cursor.execute(query, (request.user_id, request.itinerary_id))
        conn.commit()
        return {"status": "success", "message": "Đã lưu vào yêu thích."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API 7: UC08 - Lấy danh sách các nhóm ---
@itinerary_app.get("/itinerary/groups")
def get_all_groups(filter_gender: Optional[str] = Query(None)):
    print(f"ItineraryService (8004): Đang lấy danh sách nhóm, filter_gender={filter_gender}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        base_query = """
            SELECT 
                g.id, g.group_name, g.description, g.status,
                g.filter_min_age, g.filter_gender,
                u.fullname AS owner_name,
                u.username AS owner_username,
                i.name AS itinerary_name,
                i.id AS itinerary_id,
                (SELECT COUNT(*) FROM group_members gm WHERE gm.group_id = g.id) AS participant_count
            FROM groups g
            JOIN users u ON g.owner_id = u.id
            LEFT JOIN itineraries i ON g.itinerary_id = i.id
            WHERE g.status IN ('waiting', 'started')
        """
        
        params = []
        
        if filter_gender and filter_gender != 'any':
            base_query += " AND g.filter_gender = %s"
            params.append(filter_gender)
            
        base_query += " ORDER BY g.created_at DESC"
        
        cursor.execute(base_query, tuple(params))
        groups = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(groups, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()
        
# --- API 3 (Bổ sung): Lấy lộ trình đã lưu ---
@itinerary_app.get("/itinerary/get-saved-itineraries")
def get_my_saved_itineraries(user_id: int = Query(...)):
    print(f"ItineraryService (8004): User {user_id} đang lấy danh sách đã lưu.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT 
                i.id, i.name, i.description,
                u.fullname AS author_name,
                u.username AS author_username 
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

# --- API 5 (Bổ sung): Lấy lộ trình đã tạo của user ---
@itinerary_app.get("/itinerary/user-created-itineraries/{username}")
def get_user_created_itineraries(username: str, viewer_id: int = Query(...)):
    print(f"ItineraryService (8004): User {viewer_id} đang xem lộ trình của {username}.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        owner = cursor.fetchone()
        if not owner:
            raise HTTPException(status_code=404, detail="Không tìm thấy người dùng này.")
        owner_id = owner['id']
        
        is_viewing_self = (owner_id == viewer_id)
        
        base_query = """
            SELECT 
                i.id, i.name, i.description, i.is_public, i.created_at,
                g.status AS group_status 
            FROM itineraries i
            LEFT JOIN groups g ON i.id = g.itinerary_id
            WHERE i.user_id = %s
        """
        params = [owner_id]
        
        if not is_viewing_self:
            base_query += " AND i.is_public = 1"
        
        base_query += " ORDER BY i.created_at DESC"
        
        cursor.execute(base_query, params)
        itineraries = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(itineraries, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- API 6: UC08 - Tạo nhóm (từ Modal) ---
@itinerary_app.post("/itinerary/groups/create")
def create_group_from_modal(request: CreateGroupRequest, owner_id: int = Query(...)):
    print(f"ItineraryService (8004): User {owner_id} đang tạo nhóm MỚI tên là '{request.group_name}'")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        conn.start_transaction()
        
        insert_group_query = """
            INSERT INTO groups (owner_id, group_name, description, itinerary_id, 
                                filter_min_age, filter_gender, filter_interests, filter_languages, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'waiting')
        """
        cursor.execute(insert_group_query, (
            owner_id,
            request.group_name,
            request.description,
            request.itinerary_id,
            request.filter_min_age,
            request.filter_gender.value,
            request.filter_interests,
            request.filter_languages
        ))
        new_group_id = cursor.lastrowid
        
        insert_member_query = """
            INSERT INTO group_members (group_id, user_id, role)
            VALUES (%s, %s, 'owner')
        """
        cursor.execute(insert_member_query, (new_group_id, owner_id))
        
        conn.commit()
        return {"status": "success", "message": "Tạo nhóm thành công!", "group_id": new_group_id}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API 8: Kiểm tra trạng thái nhóm của User ---
@itinerary_app.get("/itinerary/groups/my-status")
def get_my_group_status(user_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT gm.group_id, gm.role, g.group_name
            FROM group_members gm
            JOIN groups g ON gm.group_id = g.id
            WHERE gm.user_id = %s AND g.status != 'closed'
        """
        cursor.execute(query, (user_id,))
        result = cursor.fetchone()
        
        if result:
            return {"in_group": True, "group_id": result['group_id'], "role": result['role'], "group_name": result['group_name']}
        else:
            return {"in_group": False}
    finally:
        cursor.close()
        conn.close()

# --- API 9: Tham gia nhóm ---
@itinerary_app.post("/itinerary/groups/join")
def join_group(group_id: int = Body(..., embed=True), user_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        check_user = "SELECT 1 FROM group_members WHERE user_id = %s"
        cursor.execute(check_user, (user_id,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Bạn đã ở trong một nhóm khác. Vui lòng rời nhóm hiện tại trước.")

        insert_query = "INSERT INTO group_members (group_id, user_id, role) VALUES (%s, %s, 'member')"
        cursor.execute(insert_query, (group_id, user_id))
        conn.commit()
        return {"status": "success", "message": "Đã tham gia nhóm!"}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API 10: Rời nhóm (Cho thành viên) ---
@itinerary_app.post("/itinerary/groups/leave")
def leave_group(user_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        delete_query = "DELETE FROM group_members WHERE user_id = %s AND role = 'member'"
        cursor.execute(delete_query, (user_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
             raise HTTPException(status_code=400, detail="Bạn không phải thành viên hoặc bạn là chủ nhóm (chủ nhóm phải hủy nhóm).")
             
        return {"status": "success", "message": "Đã rời nhóm."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API 11: Lấy chi tiết nhóm CỦA TÔI ---
@itinerary_app.get("/itinerary/groups/my-group-details")
def get_my_group_details(user_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        find_group_query = """
            SELECT g.*, gm.role as my_role
            FROM group_members gm
            JOIN groups g ON gm.group_id = g.id
            WHERE gm.user_id = %s AND g.status NOT IN ('closed', 'suspended')
        """
        cursor.execute(find_group_query, (user_id,))
        group = cursor.fetchone()
        
        if not group:
            raise HTTPException(status_code=404, detail="Bạn hiện không ở trong nhóm nào.")

        members_query = """
            SELECT u.id AS user_id, u.fullname, u.username, u.avatar_url, gm.role, gm.joined_at
            FROM group_members gm
            JOIN users u ON gm.user_id = u.id
            WHERE gm.group_id = %s
        """
        cursor.execute(members_query, (group['id'],))
        members = cursor.fetchall()
        
        locations = []
        if group['itinerary_id']:
            locations_query = """
            SELECT loc.*, il.order_index, il.custom_cost, il.custom_duration_hours
            FROM itinerary_locations il
            JOIN locations loc ON il.location_id = loc.id
            WHERE il.itinerary_id = %s
            ORDER BY il.order_index ASC
            """
            cursor.execute(locations_query, (group['itinerary_id'],))
            locations = cursor.fetchall()
        
        return JSONResponse(content=json.loads(json.dumps({
            "group": group,
            "members": members,
            "locations": locations
        }, default=json_converter)))
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 15: Báo cáo bình luận (ĐÃ CẬP NHẬT) ===
@itinerary_app.post("/itinerary/reports/comment")
def report_comment(payload: ReportCommentRequest, reporter_id: int = Query(...)):
    print(f"ItineraryService: User {reporter_id} đang báo cáo comment {payload.comment_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    query = """
        INSERT INTO reports 
        (reporter_id, report_type, reported_comment_id, reason, status)
        VALUES (%s, 'comment', %s, %s, 'new')
        ON DUPLICATE KEY UPDATE reason = VALUES(reason), updated_at = CURRENT_TIMESTAMP
    """
    
    try:
        cursor.execute(query, (
            reporter_id,
            payload.comment_id,
            payload.reason
        ))
        conn.commit()
        return {"status": "success", "message": "Đã gửi báo cáo bình luận."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 16: Lấy danh sách bình luận bị báo cáo (ĐÃ CẬP NHẬT) ===
@itinerary_app.get("/itinerary/admin/pending-comments")
def get_pending_comment_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy danh sách bình luận bị báo cáo.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
            SELECT 
                r.id AS report_id,
                r.reason,
                r.reported_comment_id,
                c.content AS comment_content,
                u.username AS reporter_username,
                c.itinerary_id,
                i.name AS itinerary_name
            FROM reports r
            JOIN comments c ON r.reported_comment_id = c.id
            JOIN users u ON r.reporter_id = u.id
            JOIN itineraries i ON c.itinerary_id = i.id
            WHERE r.report_type = 'comment' AND r.status = 'new'
            ORDER BY r.created_at ASC
        """
        cursor.execute(query)
        reports = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(reports, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 17: Xử lý báo cáo bình luận (ĐÃ CẬP NHẬT) ===
@itinerary_app.post("/itinerary/admin/review-comment")
def review_comment(payload: ReviewCommentRequest, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang xử lý báo cáo {payload.report_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        query_report = "UPDATE reports SET status = 'resolved' WHERE id = %s AND status = 'new'"
        cursor.execute(query_report, (payload.report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo này hoặc nó đã được xử lý.")

        if payload.action == 'hide':
            query_comment = "UPDATE comments SET status = 'hidden' WHERE id = %s"
            cursor.execute(query_comment, (payload.comment_id,))
            message = "Đã ẩn bình luận và đóng báo cáo."
        else:
            message = "Đã bỏ qua báo cáo."
        
        conn.commit()
        return {"status": "success", "message": message}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 18: Người dùng báo cáo (ĐÃ CẬP NHẬT) ===
@itinerary_app.post("/itinerary/reports/create")
def create_report(payload: ReportPayload, reporter_id: int = Query(...)):
    print(f"ItineraryService: User {reporter_id} đang gửi báo cáo (type: {payload.report_type}).")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    if payload.report_type in ['group', 'user']:
        check_query = "SELECT 1 FROM group_members WHERE user_id = %s AND group_id = %s"
        cursor.execute(check_query, (reporter_id, payload.group_id))
        if not cursor.fetchone():
            raise HTTPException(status_code=403, detail="Bạn phải là thành viên của nhóm để báo cáo.")

    query = """
        INSERT INTO reports 
        (reporter_id, report_type, group_id, reported_user_id, location_id, itinerary_id, reported_comment_id, reason, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'new')
        ON DUPLICATE KEY UPDATE reason = VALUES(reason), updated_at = CURRENT_TIMESTAMP
    """
    
    try:
        group_id = payload.group_id if payload.report_type in ['group', 'user'] else None
        reported_user_id = payload.reported_user_id if payload.report_type == 'user' else None
        location_id = payload.location_id if payload.report_type == 'location' else None
        itinerary_id = payload.itinerary_id if payload.report_type == 'itinerary' else None
        reported_comment_id = payload.reported_comment_id if payload.report_type == 'comment' else None
        
        cursor.execute(query, (
            reporter_id,
            payload.report_type,
            group_id,
            reported_user_id,
            location_id,
            itinerary_id,
            reported_comment_id,
            payload.reason
        ))
        conn.commit()
        return {"status": "success", "message": "Đã gửi báo cáo."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 19: Lấy danh sách báo cáo Nhóm/User (ĐÃ CẬP NHẬT) ===
@itinerary_app.get("/itinerary/admin/pending-group-reports")
def get_pending_group_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy báo cáo nhóm.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
            SELECT 
                r.id AS report_id,
                r.report_type,
                r.reason,
                r.group_id,
                g.group_name,
                r.reported_user_id,
                u_reporter.username AS reporter_username,
                u_reported.username AS reported_username,
                r.created_at
            FROM reports r
            JOIN users u_reporter ON r.reporter_id = u_reporter.id
            JOIN groups g ON r.group_id = g.id
            LEFT JOIN users u_reported ON r.reported_user_id = u_reported.id
            WHERE r.report_type IN ('group', 'user') AND r.status = 'new'
            ORDER BY r.created_at ASC
        """
        cursor.execute(query)
        reports = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(reports, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 20: Xử lý báo cáo Nhóm/User (ĐÃ CẬP NHẬT) ===
@itinerary_app.post("/itinerary/admin/review-group-report")
def review_group_report(payload: ReviewGroupReportPayload, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang xử lý báo cáo nhóm {payload.report_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        query_report = "UPDATE reports SET status = 'resolved' WHERE id = %s AND status = 'new'"
        cursor.execute(query_report, (payload.report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo này hoặc nó đã được xử lý.")

        if payload.action == 'suspend':
            query_group = "UPDATE groups SET status = 'suspended' WHERE id = %s"
            cursor.execute(query_group, (payload.group_id,))
            message = "Đã treo nhóm và đóng báo cáo."
        else:
            message = "Đã bỏ qua báo cáo."
        
        conn.commit()
        return {"status": "success", "message": message}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()



# === (MỚI) API 23: Lấy thông tin 1 địa điểm ===
@itinerary_app.get("/itinerary/locations/{location_id}")
def get_location_details(location_id: int):
    print(f"ItineraryService: Đang lấy chi tiết location {location_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = "SELECT * FROM locations WHERE id = %s"
        cursor.execute(query, (location_id,))
        location = cursor.fetchone()
        
        if not location:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm.")
            
        return JSONResponse(content=json.loads(json.dumps(location, default=json_converter)))
        
    except mysql.connector.Error as err:
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 27: UC08 - Chủ nhóm Bắt đầu hành trình ===
@itinerary_app.post("/itinerary/groups/start")
def start_group(payload: GroupActionPayload, owner_id: int = Query(...)):
    print(f"ItineraryService: Chủ nhóm {owner_id} bắt đầu nhóm {payload.group_id}")
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        query = "UPDATE groups SET status = 'started' WHERE id = %s AND owner_id = %s AND status = 'waiting'"
        cursor.execute(query, (payload.group_id, owner_id))
        conn.commit()
        
        if cursor.rowcount == 0:
             raise HTTPException(status_code=404, detail="Không tìm thấy nhóm, bạn không phải chủ nhóm, hoặc nhóm đã bắt đầu.")
             
        return {"status": "success", "message": "Nhóm đã bắt đầu hành trình!"}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()

# === (MỚI) API 28: UC08 - Chủ nhóm Kết thúc hành trình ===
@itinerary_app.post("/itinerary/groups/close")
def close_group(payload: GroupActionPayload, owner_id: int = Query(...)):
    print(f"ItineraryService: Chủ nhóm {owner_id} kết thúc nhóm {payload.group_id}")
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        query = "UPDATE groups SET status = 'closed' WHERE id = %s AND owner_id = %s AND status = 'started'"
        cursor.execute(query, (payload.group_id, owner_id))
        conn.commit()
        
        if cursor.rowcount == 0:
             raise HTTPException(status_code=404, detail="Không tìm thấy nhóm, bạn không phải chủ nhóm, hoặc nhóm chưa bắt đầu.")
             
        return {"status": "success", "message": "Nhóm đã kết thúc."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 29: UC08 - Chủ nhóm Hủy nhóm ===
@itinerary_app.post("/itinerary/groups/delete")
def delete_group(payload: GroupActionPayload, owner_id: int = Query(...)):
    print(f"ItineraryService: Chủ nhóm {owner_id} HỦY nhóm {payload.group_id}")
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        query = "DELETE FROM groups WHERE id = %s AND owner_id = %s"
        cursor.execute(query, (payload.group_id, owner_id))
        conn.commit()
        
        if cursor.rowcount == 0:
             raise HTTPException(status_code=404, detail="Không tìm thấy nhóm hoặc bạn không phải chủ nhóm.")
             
        return {"status": "success", "message": "Đã hủy nhóm thành công."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()
        
# ==============================================================
# CHAT NHÓM
# ==============================================================

# 1. LẤY TIN NHẮN (GET)
@itinerary_app.get("/itinerary/groups/{group_id}/messages")
async def get_group_messages(
    group_id: int,
    user_id: int = Query(..., description="ID người dùng hiện tại"),
    after: Optional[int] = Query(0, description="Lấy tin nhắn sau ID này")
):
    print(f"ItineraryService: User {user_id} đang lấy tin nhắn nhóm {group_id} (after={after})")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
        if not cursor.fetchone():
            raise HTTPException(403, detail="Bạn không thuộc nhóm này.")

        cursor.execute("""
            SELECT 
                gm.id, gm.message, gm.created_at,
                u.id AS user_id, u.fullname, u.username, u.avatar_url
            FROM group_messages gm
            JOIN users u ON gm.user_id = u.id
            WHERE gm.group_id = %s AND gm.id > %s
            ORDER BY gm.created_at ASC
            LIMIT 100
        """, (group_id, after))
        
        messages = cursor.fetchall()
        for msg in messages:
            if msg["created_at"]:
                msg["created_at"] = msg["created_at"].strftime("%H:%M %d/%m")

        return {"status": "success", "messages": messages}
        
    except mysql.connector.Error as e:
        raise HTTPException(500, detail=f"Lỗi CSDL: {e}")
    finally:
        cursor.close()
        conn.close()

# 2. GỬI TIN NHẮN (POST)
@itinerary_app.post("/itinerary/groups/{group_id}/messages")
async def send_group_message(
    group_id: int,
    payload: SendMessagePayload,
    user_id: int = Query(..., description="ID người gửi")
):
    message = payload.message.strip()
    if not message:
        raise HTTPException(400, detail="Tin nhắn không được để trống")
    if len(message) > 500:
        raise HTTPException(400, detail="Tin nhắn quá dài")

    print(f"ItineraryService: User {user_id} gửi: {message} trong nhóm {group_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
        if not cursor.fetchone():
            raise HTTPException(403, detail="Bạn không thuộc nhóm này.")

        cursor.execute("""
            INSERT INTO group_messages (group_id, user_id, message, created_at)
            VALUES (%s, %s, %s, NOW())
        """, (group_id, user_id, message))
        conn.commit()
        
        return {"status": "success", "message": "Đã gửi!"}
        
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(500, detail=f"Lỗi CSDL: {e}")
    finally:
        cursor.close()
        conn.close()
        
# === (MỚI) API 30: Moderate Itineraries - Lấy báo cáo lộ trình ===
@itinerary_app.get("/itinerary/admin/pending-itinerary-reports")
def get_pending_itinerary_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy báo cáo lộ trình.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
            SELECT 
                r.id AS report_id,
                r.reason,
                r.itinerary_id,
                i.name AS itinerary_name,
                u.username AS reporter_username,
                u_owner.username AS owner_username,
                r.created_at
            FROM reports r
            JOIN itineraries i ON r.itinerary_id = i.id
            JOIN users u ON r.reporter_id = u.id
            JOIN users u_owner ON i.user_id = u_owner.id
            WHERE r.report_type = 'itinerary' AND r.status = 'new'
            ORDER BY r.created_at ASC
        """
        cursor.execute(query)
        reports = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(reports, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 31: Moderate Itineraries - Xử lý báo cáo lộ trình ===
@itinerary_app.post("/itinerary/admin/review-itinerary-report")
def review_itinerary_report(payload: dict, admin_id: int = Query(...)):
    report_id = payload.get('report_id')
    itinerary_id = payload.get('itinerary_id')
    action = payload.get('action')
    
    print(f"ItineraryService: Admin {admin_id} đang xử lý báo cáo lộ trình {report_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        query_report = "UPDATE reports SET status = 'resolved' WHERE id = %s AND status = 'new'"
        cursor.execute(query_report, (report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo này hoặc nó đã được xử lý.")

        if action == 'hide':
            query_itinerary = "UPDATE itineraries SET is_public = FALSE WHERE id = %s"
            cursor.execute(query_itinerary, (itinerary_id,))
            message = "Đã ẩn lộ trình và đóng báo cáo."
        else:
            message = "Đã bỏ qua báo cáo."
        
        conn.commit()
        return {"status": "success", "message": message}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 32: Process All Reports - Tổng hợp tất cả báo cáo ===
@itinerary_app.get("/itinerary/admin/all-reports")
def get_all_pending_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy tất cả báo cáo.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
            (SELECT 
                'location' as report_type,
                r.id AS report_id,
                r.reason,
                r.created_at,
                l.name AS target_name,
                u.username AS reporter_username,
                NULL AS extra_info
            FROM reports r
            JOIN locations l ON r.location_id = l.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type = 'location' AND r.status = 'new')
            
            UNION ALL
            
            (SELECT 
                'comment' as report_type,
                r.id AS report_id,
                r.reason,
                r.created_at,
                LEFT(c.content, 50) AS target_name,
                u.username AS reporter_username,
                NULL AS extra_info
            FROM reports r
            JOIN comments c ON r.reported_comment_id = c.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type = 'comment' AND r.status = 'new')
            
            UNION ALL
            
            (SELECT 
                'group' as report_type,
                r.id AS report_id,
                r.reason,
                r.created_at,
                g.group_name AS target_name,
                u.username AS reporter_username,
                r.report_type AS extra_info
            FROM reports r
            JOIN groups g ON r.group_id = g.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type IN ('group', 'user') AND r.status = 'new')
            
            UNION ALL
            
            (SELECT 
                'itinerary' as report_type,
                r.id AS report_id,
                r.reason,
                r.created_at,
                i.name AS target_name,
                u.username AS reporter_username,
                NULL AS extra_info
            FROM reports r
            JOIN itineraries i ON r.itinerary_id = i.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type = 'itinerary' AND r.status = 'new')
            
            ORDER BY created_at ASC
        """
        cursor.execute(query)
        reports = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(reports, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- API Đăng Review (Thay thế Post Comment) ---
@itinerary_app.post("/itinerary/post-review")
def post_review(request: PostReviewRequest): # Nhớ import PostReviewRequest
    print(f"ItineraryService: User {request.user_id} đánh giá {request.rating} sao cho lộ trình {request.itinerary_id}")
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        query = """
            INSERT INTO reviews (user_id, itinerary_id, content, rating)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (request.user_id, request.itinerary_id, request.content, request.rating))
        conn.commit()
        return {"status": "success", "message": "Đã gửi đánh giá."}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API Báo cáo Review (Thay thế Report Comment) ---
@itinerary_app.post("/itinerary/reports/review")
def report_review(payload: ReportReviewRequest, reporter_id: int = Query(...)):
    print(f"ItineraryService: User {reporter_id} báo cáo review {payload.review_id}")
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Lưu ý: report_type là 'review' (phải khớp với ENUM trong DB)
        # Cột 'reported_review_id' phải khớp với tên cột bạn đã sửa trong DB
        query = """
            INSERT INTO reports 
            (reporter_id, report_type, reported_review_id, reason, status)
            VALUES (%s, 'review', %s, %s, 'new')
            ON DUPLICATE KEY UPDATE reason = VALUES(reason), updated_at = CURRENT_TIMESTAMP
        """
        cursor.execute(query, (reporter_id, payload.review_id, payload.reason))
        conn.commit()
        return {"status": "success", "message": "Đã báo cáo đánh giá."}
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Lỗi report: {err}")
        raise HTTPException(status_code=500, detail="Lỗi CSDL.")
    finally:
        cursor.close()
        conn.close()