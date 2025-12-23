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
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile, File
import os
import shutil
import uuid

# --- Pydantic Models (ĐÃ CẬP NHẬT ĐẦY ĐỦ CÁC TRƯỜNG RATING) ---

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

# --- Model Phản hồi (Response Models) ---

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

# (SỬA) Cập nhật CommentDetail để bao gồm rating và avatar
class CommentDetail(BaseModel):
    id: int
    content: str
    author_name: str
    author_username: str
    author_avatar: Optional[str] = None # (MỚI)
    rating: int = 0 # (MỚI) Thêm trường này để hiện sao
    created_at: datetime

# (SỬA) Cập nhật ItineraryInfo để bao gồm avg_rating
class ItineraryInfo(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    author_name: str
    author_username: str 
    is_saved_by_user: bool
    avg_rating: float = 0.0 # (MỚI)
    review_count: int = 0   # (MỚI)

class FullItineraryDetails(BaseModel):
    info: ItineraryInfo
    locations: List[LocationDetail]
    comments: List[CommentDetail]

# --- Các Model Request Khác ---

class ReviewCommentRequest(BaseModel):
    report_id: int
    comment_id: int
    action: str

class ReportPayload(BaseModel):
    report_type: str  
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

class TrackCopyRequest(BaseModel):
    itinerary_id: int
    
# --- Khởi tạo Service ---
itinerary_app = FastAPI(title="Itinerary Service")

UPLOAD_DIR = "static/review_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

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
        
        for loc in request.locations:
            if loc.custom_cost is not None:
                total_cost += loc.custom_cost
            if loc.custom_duration_hours is not None:
                total_duration += loc.custom_duration_hours
        
        query_update_totals = """
            UPDATE itineraries
            SET total_budget = %s, total_duration_hours = %s
            WHERE id = %s
        """
        cursor.execute(query_update_totals, (total_cost, total_duration, new_itinerary_id))

        conn.commit() 
        return {"status": "success", "itinerary_id": new_itinerary_id}
    except mysql.connector.Error as err:
        conn.rollback() 
        print(f"Lỗi khi tạo lộ trình: {err}")
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL khi tạo lộ trình: {err}")
    finally:
        cursor.close()
        conn.close()

# File: SOA-Final/Services/itinerary_service.py

# ... (các import và code phía trên giữ nguyên)

# === ENDPOINT 3: Get Public Itineraries ===
@itinerary_app.post("/itinerary/get-public")
def get_public_itineraries(
    query: Optional[str] = Form(None),
    duration: Optional[str] = Form(None),
    budget: Optional[str] = Form(None),
    page: int = Form(1)
):
    # 1. Xử lý dữ liệu đầu vào: Chuyển "null", "undefined", rỗng thành None
    duration_float = float(duration) if duration and duration not in ["None", "null", "undefined", ""] else None
    budget_float = float(budget) if budget and budget not in ["None", "null", "undefined", ""] else None
    
    print(f"ItineraryService: query='{query}', duration={duration_float}, budget={budget_float}, page={page}")
    
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    limit = 5 
    offset = (page - 1) * limit
    
    # Chuẩn bị mẫu tìm kiếm
    search_pattern = f"%{query}%" if query else None
    
    try:
        # --- QUERY CHÍNH (Đã XÓA loc.address) ---
        base_query = """
            SELECT 
                i.id, i.name, i.description, 
                i.total_budget, i.total_duration_hours,
                u.fullname AS author_name,
                u.username AS author_username,
                COALESCE(AVG(r.rating_stars), 0) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            LEFT JOIN ratings r ON i.id = r.itinerary_id 
            WHERE i.is_public = 1
                AND (
                    (%s IS NULL) OR                 -- 1. query
                    (i.name LIKE %s) OR             -- 2. search_pattern
                    (EXISTS (
                        SELECT 1 
                        FROM itinerary_locations il
                        JOIN locations loc ON il.location_id = loc.id
                        WHERE il.itinerary_id = i.id 
                          AND (loc.name LIKE %s)    -- 3. search_pattern (CHỈ TÌM THEO TÊN)
                    ))
                )
                AND (%s IS NULL OR i.total_duration_hours <= %s) -- 4, 5. duration
                AND (%s IS NULL OR i.total_budget <= %s)         -- 6, 7. budget
            GROUP BY i.id, i.name, i.description, i.total_budget, i.total_duration_hours, u.fullname, u.username
            ORDER BY i.created_at DESC 
            LIMIT %s OFFSET %s                                   -- 8, 9. paging
        """
        
        # Danh sách tham số (Đúng 9 tham số)
        params = [
            query,                 
            search_pattern,        
            search_pattern,        
            duration_float, duration_float, 
            budget_float, budget_float,     
            limit, offset                   
        ]
        
        cursor.execute(base_query, tuple(params))
        itineraries = cursor.fetchall()
        
        # --- QUERY ĐẾM TỔNG (Cũng XÓA loc.address) ---
        count_query = """
            SELECT COUNT(*) as total 
            FROM itineraries i 
            WHERE i.is_public = 1
                AND (
                    (%s IS NULL) OR 
                    (i.name LIKE %s) OR 
                    (EXISTS (
                        SELECT 1 
                        FROM itinerary_locations il
                        JOIN locations loc ON il.location_id = loc.id
                        WHERE il.itinerary_id = i.id 
                          AND (loc.name LIKE %s) -- CHỈ TÌM THEO TÊN
                    ))
                )
                AND (%s IS NULL OR i.total_duration_hours <= %s)
                AND (%s IS NULL OR i.total_budget <= %s)
        """
        
        # Danh sách tham số đếm (Đúng 7 tham số)
        count_params = [
            query, 
            search_pattern, 
            search_pattern, 
            duration_float, duration_float,
            budget_float, budget_float
        ]
        
        cursor.execute(count_query, tuple(count_params))
        total_res = cursor.fetchone()
        total_items = total_res['total'] if total_res else 0
        total_pages = (total_items + limit - 1) // limit

        return JSONResponse(content={
            "itineraries": json.loads(json.dumps(itineraries, default=json_converter)),
            "total_pages": total_pages,
            "current_page": page
        })
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn SQL: {err}") # Xem log này nếu còn lỗi
        raise HTTPException(status_code=500, detail=f"Lỗi truy vấn CSDL: {str(err)}")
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
        
        return JSONResponse(content=json.loads(json.dumps(locations_from_db, default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 4.B: TÌM API ---
@itinerary_app.post("/itinerary/find-location-api")
def find_location_api(query: str = Form(...)):
    print(f"ItineraryService (8004): Nhận yêu cầu tìm API TỐI ƯU HÓA: query={query}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    
    try:
        res = requests.post(f"{MAP_SERVICE_URL}/map/places-search", json={"query": query} ) 
        
        if res.status_code != 200:
            if res.status_code == 404: return JSONResponse(content=[]) 
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail", "Lỗi từ Map Service"))
        
        places_data = res.json()
        if not places_data or len(places_data) == 0:
            return JSONResponse(content=[])

        place_ids_from_api = []
        place_summary_map = {} 
        
        for p in places_data:
            pid = p.get('place_id') or p['name']
            place_ids_from_api.append(pid)
            place_summary_map[pid] = p

        cursor_check = conn.cursor(dictionary=True)
        placeholders = ', '.join(['%s'] * len(place_ids_from_api))
        query_check_db = f"SELECT * FROM locations WHERE google_place_id IN ({placeholders})"
        
        cursor_check.execute(query_check_db, tuple(place_ids_from_api))
        locations_in_db = cursor_check.fetchall()
        cursor_check.close()
        
        locations_to_return = list(locations_in_db) 
        
        place_ids_in_db = {loc['google_place_id'] for loc in locations_in_db}
        place_ids_to_fetch = [pid for pid in place_ids_from_api if pid not in place_ids_in_db]

        if place_ids_to_fetch:
            insert_data_list = []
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
                
                cursor_select_new = conn.cursor(dictionary=True)
                placeholders_new = ', '.join(['%s'] * len(place_ids_to_fetch))
                query_select_new = f"SELECT * FROM locations WHERE google_place_id IN ({placeholders_new})"
                cursor_select_new.execute(query_select_new, tuple(place_ids_to_fetch))
                
                newly_inserted_locations = cursor_select_new.fetchall()
                locations_to_return.extend(newly_inserted_locations)
                cursor_select_new.close()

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
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Lỗi kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # 1. Lấy thông tin + Rating (Đã sửa model ItineraryInfo để chứa avg_rating)
        query_info = """
            SELECT 
                i.id, i.name, i.description, 
                u.fullname AS author_name, u.username AS author_username,
                COALESCE(AVG(r.rating_stars), 0) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            LEFT JOIN ratings r ON i.id = r.itinerary_id
            WHERE i.id = %s
            GROUP BY i.id
        """
        cursor.execute(query_info, (itinerary_id,))
        info = cursor.fetchone()
        if not info:
            raise HTTPException(status_code=404, detail="Không tìm thấy lộ trình.")

        # 2. Lấy Locations
        query_locs = """
            SELECT loc.*, il.order_index, il.custom_cost, il.custom_duration_hours
            FROM itinerary_locations il
            JOIN locations loc ON il.location_id = loc.id
            WHERE il.itinerary_id = %s
            ORDER BY il.order_index ASC
        """
        cursor.execute(query_locs, (itinerary_id,))
        locations = cursor.fetchall()

        # 3. Lấy Reviews (Đã sửa model CommentDetail để chứa rating)
        query_reviews = """
            SELECT 
                r.id, r.review_text AS content, r.rating_stars AS rating, r.created_at, 
                u.fullname AS author_name,
                u.username AS author_username,
                u.avatar_url AS author_avatar,
                GROUP_CONCAT(ri.image_url SEPARATOR ',') as review_images
            FROM ratings r
            JOIN users u ON r.user_id = u.id
            LEFT JOIN review_images ri ON r.id = ri.rating_id
            WHERE r.itinerary_id = %s
            GROUP BY r.id
            ORDER BY r.created_at DESC
        """
        cursor.execute(query_reviews, (itinerary_id,))
        raw_reviews = cursor.fetchall()

        reviews = []
        all_gallery_images = []

        for r in raw_reviews:
            imgs = []
            if r['review_images']:
                imgs = r['review_images'].split(',')
                all_gallery_images.extend(imgs)
            
            # Convert lại thành dict để khớp model
            r_dict = dict(r)
            r_dict['images'] = imgs # Thêm field images
            # Xóa key cũ để tránh lỗi model strict (nếu có)
            if 'review_images' in r_dict: del r_dict['review_images']
            
            reviews.append(r_dict)

        # 4. Kiểm tra đã lưu
        query_saved = "SELECT 1 FROM saved_itineraries WHERE user_id = %s AND itinerary_id = %s"
        cursor.execute(query_saved, (user_id, itinerary_id))
        is_saved = cursor.fetchone() is not None

        response_data = {
            "info": {**info, "is_saved_by_user": is_saved},
            "locations": locations,
            "comments": reviews,
            "gallery": all_gallery_images[:5]
        }
        
        # Bây giờ Pydantic sẽ chấp nhận các trường avg_rating và rating
        return JSONResponse(content=json.loads(json.dumps(response_data, default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi chi tiết: {err}")
        raise HTTPException(status_code=500, detail="Lỗi CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 6: Save to Favorites ---
@itinerary_app.post("/itinerary/save-favorite")
def save_favorite(request: SaveFavoriteRequest):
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
        cursor.execute("SELECT user_id FROM itineraries WHERE id = %s", (request.itinerary_id,))
        owner_res = cursor.fetchone()
        if owner_res:
            # Nếu cursor không phải dictionary=True thì owner_res là tuple (id,)
            # Kiểm tra kiểu dữ liệu để lấy id cho đúng
            owner_id = owner_res['user_id'] if isinstance(owner_res, dict) else owner_res[0]
            
            if owner_id != request.user_id: # Không cộng điểm nếu tự save bài mình
                cursor.execute("UPDATE users SET contribution_points = contribution_points + 1 WHERE id = %s", (owner_id,))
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
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()
        
# --- API 3 (Bổ sung): Lấy lộ trình đã lưu ---
@itinerary_app.get("/itinerary/get-saved-itineraries")
def get_my_saved_itineraries(user_id: int = Query(...)):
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
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- API 5 (Bổ sung): Lấy lộ trình đã tạo của user ---
@itinerary_app.get("/itinerary/user-created-itineraries/{username}")
def get_user_created_itineraries(username: str, viewer_id: int = Query(...)):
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
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- API 6: UC08 - Tạo nhóm (từ Modal) ---
@itinerary_app.post("/itinerary/groups/create")
def create_group_from_modal(request: CreateGroupRequest, owner_id: int = Query(...)):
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

# --- (SỬA LẠI HOÀN TOÀN) API Đăng Review có ảnh ---
@itinerary_app.post("/itinerary/post-review")
def post_review(
    user_id: int = Form(...),
    itinerary_id: int = Form(...),
    content: str = Form(...),
    rating: int = Form(...),
    images: List[UploadFile] = File(None) # (MỚI) Nhận danh sách file
):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        
        # 1. Kiểm tra tự đánh giá
        cursor.execute("SELECT user_id FROM itineraries WHERE id = %s", (itinerary_id,))
        itinerary = cursor.fetchone()
        if not itinerary:
            raise HTTPException(status_code=404, detail="Lộ trình không tồn tại.")
        if itinerary['user_id'] == user_id:
            raise HTTPException(status_code=403, detail="Không thể tự đánh giá lộ trình của mình.")

        # 2. Lưu Rating
        # Lưu ý: Logic này đang insert mới hoặc update cũ. 
        # Để đơn giản cho phần ảnh, ta sẽ xóa ảnh cũ nếu update (hoặc chỉ insert mới).
        # Ở đây giả sử insert/update rating trước.
        query_rating = """
            INSERT INTO ratings (user_id, itinerary_id, review_text, rating_stars)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
                review_text = VALUES(review_text), 
                rating_stars = VALUES(rating_stars),
                created_at = NOW()
        """
        cursor.execute(query_rating, (user_id, itinerary_id, content, rating))
        
        # Lấy ID của rating vừa insert/update
        # Vì ON DUPLICATE KEY UPDATE không trả lastrowid chính xác nếu update, 
        # ta cần select lại id.
        cursor.execute("SELECT id FROM ratings WHERE user_id = %s AND itinerary_id = %s", (user_id, itinerary_id))
        rating_row = cursor.fetchone()
        rating_id = rating_row['id']

        # 3. Xử lý ảnh (Nếu có)
        if images:
            saved_image_urls = []
            for image in images:
                if image.filename:
                    # Tạo tên file unique
                    file_ext = image.filename.split(".")[-1]
                    filename = f"{uuid.uuid4()}.{file_ext}"
                    file_path = os.path.join(UPLOAD_DIR, filename)
                    
                    # Lưu file xuống ổ cứng
                    with open(file_path, "wb") as buffer:
                        shutil.copyfileobj(image.file, buffer)
                    
                    # URL để truy cập (Lưu ý: port 8004 là service này)
                    image_url = f"http://127.0.0.1:8004/static/review_images/{filename}"
                    saved_image_urls.append((rating_id, image_url))
            
            if saved_image_urls:
                cursor.executemany(
                    "INSERT INTO review_images (rating_id, image_url) VALUES (%s, %s)", 
                    saved_image_urls
                )

        cursor.execute("UPDATE users SET contribution_points = contribution_points + 2 WHERE id = %s", (user_id,))

        # [MỚI] Nếu đánh giá 5 sao -> Cộng 5 điểm cho CHỦ LỘ TRÌNH (Owner)
        if rating == 5:
            # Lấy ID chủ sở hữu
            cursor.execute("SELECT user_id FROM itineraries WHERE id = %s", (itinerary_id,))
            owner_res = cursor.fetchone()
            if owner_res:
                owner_id = owner_res['user_id']
                # Tránh cộng điểm nếu tự review 5 sao cho mình (nếu chưa chặn ở trên)
                if owner_id != user_id:
                    cursor.execute("UPDATE users SET contribution_points = contribution_points + 5 WHERE id = %s", (owner_id,))
        conn.commit()
        return {"status": "success", "message": "Đã gửi đánh giá kèm ảnh."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API Báo cáo Review (Thay thế Report Comment) ---
@itinerary_app.post("/itinerary/reports/review")
def report_review(payload: ReportReviewRequest, reporter_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # reported_rating_id thay vì reported_review_id
        query = """
            INSERT INTO reports 
            (reporter_id, report_type, reported_rating_id, reason, status)
            VALUES (%s, 'rating', %s, %s, 'new')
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

# === API 23: Lấy thông tin 1 địa điểm ===
@itinerary_app.get("/itinerary/locations/{location_id}")
def get_location_details(location_id: int):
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

# === API đóng góp địa điểm (KHÔNG CẦN DUYỆT) ===
@itinerary_app.post("/itinerary/destinations/add")
def add_new_destination(
    payload: dict = Body(...),
    contributor_id: int = Query(...)
):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Bỏ cột status và contributor_id vì DB cũ không có
        query = """
            INSERT INTO locations 
            (name, description, latitude, longitude, estimated_cost, estimated_duration_hours, 
             category)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (
            payload['name'], 
            payload.get('description'), 
            payload['latitude'], 
            payload['longitude'], 
            payload.get('estimated_cost', 0),
            payload.get('estimated_duration_hours', 1),
            payload.get('category', 'other')
        ))
        conn.commit()
        return {"status": "success", "message": "Đã thêm địa điểm thành công!"}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === API 27: UC08 - Chủ nhóm Bắt đầu hành trình ===
@itinerary_app.post("/itinerary/groups/start")
def start_group(payload: GroupActionPayload, owner_id: int = Query(...)):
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

# === API 28: UC08 - Chủ nhóm Kết thúc hành trình ===
@itinerary_app.post("/itinerary/groups/close")
def close_group(payload: GroupActionPayload, owner_id: int = Query(...)):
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

# === API 29: UC08 - Chủ nhóm Hủy nhóm ===
@itinerary_app.post("/itinerary/groups/delete")
def delete_group(payload: GroupActionPayload, owner_id: int = Query(...)):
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
        
# === API 30: Moderate Itineraries - Lấy báo cáo lộ trình ===
@itinerary_app.get("/itinerary/admin/pending-itinerary-reports")
def get_pending_itinerary_reports(admin_id: int = Query(...)):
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

# === API 31: Moderate Itineraries - Xử lý báo cáo lộ trình ===
@itinerary_app.post("/itinerary/admin/review-itinerary-report")
def review_itinerary_report(payload: dict, admin_id: int = Query(...)):
    report_id = payload.get('report_id')
    itinerary_id = payload.get('itinerary_id')
    action = payload.get('action')
    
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

# === API 33: Tạo báo cáo (Endpoint chung cho mọi loại report) ===
@itinerary_app.post("/itinerary/reports/create")
def create_report(payload: ReportPayload, reporter_id: int = Query(...)):
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    # Logic kiểm tra phụ (Ví dụ: phải là thành viên nhóm mới được báo cáo nhóm)
    if payload.report_type in ['group', 'user'] and payload.group_id:
        check_query = "SELECT 1 FROM group_members WHERE user_id = %s AND group_id = %s"
        cursor.execute(check_query, (reporter_id, payload.group_id))
        if not cursor.fetchone():
            raise HTTPException(status_code=403, detail="Bạn phải là thành viên của nhóm để báo cáo.")
            
    try:
        # Tự động chọn ID phù hợp dựa trên report_type
        # reported_rating_id dùng cho report_type='rating' (đã sửa tên)
        # Sử dụng ON DUPLICATE KEY UPDATE để cập nhật lý do nếu báo cáo lại
        query = """
            INSERT INTO reports 
            (reporter_id, report_type, group_id, reported_user_id, reported_rating_id, itinerary_id, reason, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'new')
            ON DUPLICATE KEY UPDATE reason = VALUES(reason) 
        """
        # Sử dụng reported_review_id trong payload để mapping sang reported_rating_id trong DB
        reported_rating_id = payload.reported_review_id if payload.report_type == 'rating' else None

        cursor.execute(query, (
            reporter_id, 
            payload.report_type, 
            payload.group_id, 
            payload.reported_user_id, 
            reported_rating_id,
            payload.itinerary_id,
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

@itinerary_app.post("/itinerary/track-copy")
def track_itinerary_copy(request: TrackCopyRequest):
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Lỗi kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        # Lấy chủ sở hữu
        cursor.execute("SELECT user_id FROM itineraries WHERE id = %s", (request.itinerary_id,))
        owner = cursor.fetchone()
        
        if owner:
            # Cộng 5 điểm cho chủ lộ trình gốc
            cursor.execute("UPDATE users SET contribution_points = contribution_points + 5 WHERE id = %s", (owner['user_id'],))
            conn.commit()
            return {"status": "success", "message": "Đã ghi nhận lượt copy."}
        else:
             raise HTTPException(status_code=404, detail="Lộ trình không tồn tại.")
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Lỗi track copy: {err}")
        # Không return lỗi 500 để tránh làm gián đoạn trải nghiệm người dùng ở frontend
        return {"status": "error", "detail": str(err)}
    finally:
        cursor.close()
        conn.close()

# ==============================================================
# PHẦN BỔ SUNG CHO ADMIN (REPORTS) - Dán vào cuối file itinerary_service.py
# ==============================================================

# 1. LẤY TẤT CẢ BÁO CÁO (Cho tab "Tất cả báo cáo")
@itinerary_app.get("/itinerary/admin/all-reports")
def get_all_reports(admin_id: int = Query(...)):
    conn = get_db_connection()
    if conn is None: raise HTTPException(503, detail="Lỗi kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    try:
        # Query này lấy thông tin từ nhiều bảng để hiển thị tên đối tượng bị báo cáo
        query = """
            SELECT 
                r.id AS report_id,
                r.report_type,
                r.reason,
                r.created_at,
                u.username AS reporter_username,
                CASE 
                    WHEN r.report_type = 'group' THEN g.group_name
                    WHEN r.report_type = 'itinerary' THEN i.name
                    WHEN r.report_type = 'rating' THEN CONCAT(SUBSTRING(rt.review_text, 1, 30), '...')
                    WHEN r.report_type = 'user' THEN u2.username
                    WHEN r.report_type = 'location' THEN l.name
                    ELSE 'N/A'
                END AS target_name
            FROM reports r
            JOIN users u ON r.reporter_id = u.id
            LEFT JOIN groups g ON r.group_id = g.id
            LEFT JOIN itineraries i ON r.itinerary_id = i.id
            LEFT JOIN ratings rt ON r.reported_rating_id = rt.id
            LEFT JOIN users u2 ON r.reported_user_id = u2.id
            LEFT JOIN locations l ON r.location_id = l.id
            WHERE r.status = 'new'
            ORDER BY r.created_at DESC
        """
        cursor.execute(query)
        reports = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(reports, default=json_converter)))
    finally:
        cursor.close()
        conn.close()

# 2. LẤY BÁO CÁO NHÓM
@itinerary_app.get("/itinerary/admin/pending-group-reports")
def get_pending_group_reports(admin_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT 
                r.id AS report_id, r.report_type, r.reason, r.group_id,
                g.group_name,
                u_reported.username AS reported_username, -- Nếu là báo cáo user trong nhóm
                u.username AS reporter_username
            FROM reports r
            JOIN users u ON r.reporter_id = u.id
            LEFT JOIN groups g ON r.group_id = g.id
            LEFT JOIN users u_reported ON r.reported_user_id = u_reported.id
            WHERE r.report_type IN ('group', 'user') AND r.status = 'new'
        """
        cursor.execute(query)
        return JSONResponse(content=json.loads(json.dumps(cursor.fetchall(), default=json_converter)))
    finally:
        cursor.close()
        conn.close()

# 3. XỬ LÝ BÁO CÁO NHÓM
@itinerary_app.post("/itinerary/admin/review-group-report")
def review_group_report(payload: ReviewGroupReportPayload, admin_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        conn.start_transaction()
        # Đánh dấu báo cáo đã xử lý
        cursor.execute("UPDATE reports SET status = 'resolved' WHERE id = %s", (payload.report_id,))
        
        msg = "Đã bỏ qua báo cáo."
        if payload.action == 'suspend':
            cursor.execute("UPDATE groups SET status = 'suspended' WHERE id = %s", (payload.group_id,))
            msg = "Đã treo nhóm vi phạm."
            
        conn.commit()
        return {"status": "success", "message": msg}
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(500, detail=str(err))
    finally:
        cursor.close()
        conn.close()

# 4. LẤY BÁO CÁO BÌNH LUẬN (RATING)
@itinerary_app.get("/itinerary/admin/pending-comments")
def get_pending_comment_reports(admin_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT 
                r.id AS report_id, r.reason,
                rt.id AS reported_comment_id, -- Mapping với frontend
                rt.review_text AS comment_content,
                u.username AS reporter_username
            FROM reports r
            JOIN ratings rt ON r.reported_rating_id = rt.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type = 'rating' AND r.status = 'new'
        """
        cursor.execute(query)
        return JSONResponse(content=json.loads(json.dumps(cursor.fetchall(), default=json_converter)))
    finally:
        cursor.close()
        conn.close()

# 5. XỬ LÝ BÁO CÁO BÌNH LUẬN
@itinerary_app.post("/itinerary/admin/review-comment")
def review_comment(payload: ReviewReviewRequest, admin_id: int = Query(...)):
    # Lưu ý: Sử dụng ReviewReviewRequest đã định nghĩa ở trên
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        conn.start_transaction()
        cursor.execute("UPDATE reports SET status = 'resolved' WHERE id = %s", (payload.report_id,))
        
        msg = "Đã bỏ qua."
        if payload.action == 'hide':
            # Xóa nội dung review vi phạm
            cursor.execute("UPDATE ratings SET review_text = '[Nội dung bị ẩn do vi phạm]' WHERE id = %s", (payload.review_id,))
            msg = "Đã ẩn nội dung bình luận."

        conn.commit()
        return {"status": "success", "message": msg}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# 6. LẤY BÁO CÁO ĐỊA ĐIỂM
@itinerary_app.get("/itinerary/admin/pending-location-reports")
def get_pending_location_reports(admin_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT 
                r.id AS report_id, r.reason, r.location_id,
                l.name AS location_name,
                u.username AS reporter_username
            FROM reports r
            JOIN locations l ON r.location_id = l.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type = 'location' AND r.status = 'new'
        """
        cursor.execute(query)
        return JSONResponse(content=json.loads(json.dumps(cursor.fetchall(), default=json_converter)))
    finally:
        cursor.close()
        conn.close()

# 7. XỬ LÝ BÁO CÁO ĐỊA ĐIỂM
@itinerary_app.post("/itinerary/admin/review-location-report")
def review_location_report(payload: ReviewLocationReportPayload, admin_id: int = Query(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        conn.start_transaction()
        cursor.execute("UPDATE reports SET status = 'resolved' WHERE id = %s", (payload.report_id,))
        
        msg = "Đã bỏ qua."
        if payload.action == 'hide':
            # Đánh dấu địa điểm bị ẩn bằng cách thêm tiền tố vào tên (vì chưa có cột status cho địa điểm bị report)
            cursor.execute("UPDATE locations SET name = CONCAT('[BỊ ẨN] ', name) WHERE id = %s", (payload.location_id,))
            msg = "Đã ẩn địa điểm."

        conn.commit()
        return {"status": "success", "message": msg}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, detail=str(e))
    finally:
        cursor.close()
        conn.close()