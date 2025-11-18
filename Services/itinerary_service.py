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
    report_type: str # 'location', 'group' hoặc 'user'
    reason: str
    group_id: Optional[int] = None
    reported_user_id: Optional[int] = None
    location_id: Optional[int] = None #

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

class GroupActionPayload(BaseModel):
    group_id: int
# --- Khởi tạo Service ---
itinerary_app = FastAPI(title="Itinerary Service")
itinerary_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
class ReviewEditSuggestionPayload(BaseModel):
    suggestion_id: int
    location_id: int
    action: str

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
    # (SỬA) Thêm các tham số mới cho Req 1 & 2
    query: Optional[str] = Form(None),
    duration: Optional[float] = Form(None),
    budget: Optional[float] = Form(None),
    page: int = Form(1) # Tham số cho phân trang
):
    print(f"ItineraryService (8004): Lấy lộ trình, query={query}, duration={duration}, budget={budget}, page={page}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    # (MỚI) Logic phân trang (Yêu cầu 2)
    limit = 5 # Trả về 5 mục mỗi trang
    offset = (page - 1) * limit
    
    try:
        # (SỬA) Query phức tạp hơn
        base_query = """
            SELECT DISTINCT
                i.id, i.name, i.description, 
                i.total_budget, i.total_duration_hours,
                u.fullname AS author_name,
                u.username AS author_username
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
        """ 
        params = []
        where_clauses = []

        # (MỚI - Yêu cầu 1) Tìm theo tên lộ trình HOẶC tên địa điểm
        if query:
            # Thêm JOIN
            base_query += """
                LEFT JOIN itinerary_locations il ON i.id = il.itinerary_id
                LEFT JOIN locations loc ON il.location_id = loc.id
            """
            # Thêm WHERE
            where_clauses.append("(i.name LIKE %s OR loc.name LIKE %s)")
            params.append(f"%{query}%")
            params.append(f"%{query}%")

        # (MỚI - Yêu cầu 2) Lọc theo Budget/Duration
        # Giả sử bảng 'itineraries' của bạn có cột total_budget và total_duration_hours
        # Nếu không, bạn cần tính toán chúng (sẽ phức tạp hơn)
        if duration is not None:
            # (SỬA) Dùng COALESCE để coi NULL là 0
            where_clauses.append("COALESCE(i.total_duration_hours, 0) <= %s")
            params.append(duration)
        if budget is not None:
            # (SỬA) Dùng COALESCE để coi NULL là 0
            where_clauses.append("COALESCE(i.total_budget, 0) <= %s")
            params.append(budget)

        # Luôn là public
        where_clauses.append("i.is_public = 1")
        
        if where_clauses:
            base_query += " WHERE " + " AND ".join(where_clauses)

        # (MỚI) Thêm LIMIT và OFFSET
        base_query += " ORDER BY i.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cursor.execute(base_query, tuple(params))
        itineraries = cursor.fetchall()
        
        # (MỚI) Lấy tổng số trang để làm pagination
        count_query = "SELECT COUNT(DISTINCT i.id) as total FROM itineraries i "
        count_params = []
        
        # Thêm JOIN/WHERE nếu có
        if query:
            count_query += """
                LEFT JOIN itinerary_locations il ON i.id = il.itinerary_id
                LEFT JOIN locations loc ON il.location_id = loc.id
            """
        if where_clauses:
             count_query += " WHERE " + " AND ".join(where_clauses)
             count_params = params[:-2] # Lấy lại params, bỏ 2 cái cuối (LIMIT, OFFSET)
             
        cursor.execute(count_query, tuple(count_params))
             
        total_items = cursor.fetchone()['total']
        total_pages = (total_items + limit - 1) // limit # Phép chia làm tròn lên

        # Trả về đối tượng JSON mới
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
    # (Tùy chọn) Giữ lại các bộ lọc nếu bạn muốn dùng ở bước tìm CSDL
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
        
        # Logic query CSDL (lấy từ hàm find_location cũ)
        query_db = """
            SELECT id, name, description, image_url, latitude, longitude, 
                   estimated_cost, estimated_duration_hours, category
            FROM locations
            WHERE name LIKE %s AND status = 'active'
        """
        params = [search_query]
        
        # Thêm các điều kiện lọc nếu chúng được cung cấp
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
        
        # Chỉ trả về kết quả từ CSDL
        print(f"Tìm thấy {len(locations_from_db)} kết quả từ CSDL.")
        return JSONResponse(content=json.loads(json.dumps(locations_from_db, default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- (SỬA LẠI) ENDPOINT 4.B: TÌM API (TỐI ƯU HÓA, TRÁNH GỌI TRÙNG) ---
@itinerary_app.post("/itinerary/find-location-api")
def find_location_api(query: str = Form(...)):
    print(f"ItineraryService (8004): Nhận yêu cầu tìm API TỐI ƯU HÓA: query={query}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    
    try:
        # 1. Gọi Map Service (Port 8003) - Lấy 5 kết quả
        print("Đang gọi Map Service (Port 8003) endpoint /map/places-search...")
        res = requests.post(f"{MAP_SERVICE_URL}/map/places-search", json={"query": query} ) 
        
        if res.status_code != 200:
            if res.status_code == 404: return JSONResponse(content=[]) 
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail", "Lỗi từ Map Service"))
        
        places_data = res.json() # Đây là 1 DANH SÁCH 5
        if not places_data or len(places_data) == 0:
            return JSONResponse(content=[])

        print(f"Map Service trả về {len(places_data)} kết quả (tối đa 5).")

        # (MỚI) 2. Tách place_id và kiểm tra CSDL (Cache check)
        place_ids_from_api = []
        # Tạo map để truy cập nhanh thông tin tóm tắt
        place_summary_map = {} 
        
        for p in places_data:
            # 'place_id' từ map_service.py
            pid = p.get('place_id') or p['name'] # Dùng place_id, backup bằng name
            place_ids_from_api.append(pid)
            place_summary_map[pid] = p

        cursor_check = conn.cursor(dictionary=True)
        placeholders = ', '.join(['%s'] * len(place_ids_from_api))
        query_check_db = f"SELECT * FROM locations WHERE google_place_id IN ({placeholders})"
        
        cursor_check.execute(query_check_db, tuple(place_ids_from_api))
        locations_in_db = cursor_check.fetchall()
        cursor_check.close()
        
        # Đây là list kết quả cuối cùng, bắt đầu bằng các địa điểm đã có
        locations_to_return = list(locations_in_db) 
        
        # (MỚI) 3. Lọc ra các địa điểm CHƯA có trong CSDL
        place_ids_in_db = {loc['google_place_id'] for loc in locations_in_db}
        place_ids_to_fetch = [pid for pid in place_ids_from_api if pid not in place_ids_in_db]
        
        print(f"Đã tìm thấy {len(locations_in_db)} địa điểm trong CSDL (cache).")
        print(f"Cần fetch {len(place_ids_to_fetch)} địa điểm mới từ Place Detail.")

        # (MỚI) 4. Chỉ gọi API Detail và INSERT các địa điểm mới
        if place_ids_to_fetch:
            insert_data_list = []
            query_insert = """
                INSERT INTO locations 
                (name, description, latitude, longitude, google_place_id, image_url,
                 estimated_cost, estimated_duration_hours, category, status)
                VALUES (%s, %s, %s, %s, %s, %s, 0, 1, 'other', 'active')
            """ # Bỏ ON DUPLICATE KEY vì đã lọc
            
            for pid in place_ids_to_fetch:
                place_summary = place_summary_map[pid] # Lấy thông tin tóm tắt
                image_url = None
                description = place_summary.get('formatted_address', 'Địa điểm từ Map4D')

                try:
                    # (SỬA) Gọi API Place Detail của map_service
                    res_detail = requests.get(f"{MAP_SERVICE_URL}/map/place-detail/{pid}")
                    if res_detail.status_code == 200:
                        detail_data = res_detail.json()
                        image_url = detail_data.get('image_url')
                        if detail_data.get('description'):
                            description = detail_data['description']
                except Exception:
                    pass # Bỏ qua nếu lỗi detail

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
                
                # (MỚI) 5. Lấy lại các địa điểm VỪA MỚI INSERT
                cursor_select_new = conn.cursor(dictionary=True)
                placeholders_new = ', '.join(['%s'] * len(place_ids_to_fetch))
                query_select_new = f"SELECT * FROM locations WHERE google_place_id IN ({placeholders_new})"
                cursor_select_new.execute(query_select_new, tuple(place_ids_to_fetch))
                
                newly_inserted_locations = cursor_select_new.fetchall()
                locations_to_return.extend(newly_inserted_locations) # Thêm vào list trả về
                cursor_select_new.close()

        # 6. Trả về (đã bao gồm cả cache và mới)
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
    print(f"ItineraryService (8004): Nhận yêu cầu chi tiết cho ID: {itinerary_id}, User: {user_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query_info = """
            SELECT i.id, i.name, i.description, u.fullname AS author_name, u.username AS author_username
            FROM itineraries i
            JOIN users u ON i.user_id = u.id
            WHERE i.id = %s
        """ 
        cursor.execute(query_info, (itinerary_id,))
        info = cursor.fetchone()
        if not info:
            raise HTTPException(status_code=404, detail="Không tìm thấy lộ trình.")

        query_locs = """
            SELECT loc.*, il.order_index
            FROM itinerary_locations il
            JOIN locations loc ON il.location_id = loc.id
            WHERE il.itinerary_id = %s
            ORDER BY il.order_index ASC
        """ 
        cursor.execute(query_locs, (itinerary_id,))
        locations = cursor.fetchall()

        query_comments = """
            SELECT c.id, c.content, c.created_at, 
                   u.fullname AS author_name,
                   u.username AS author_username
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.itinerary_id = %s AND c.status = 'visible'
            ORDER BY c.created_at DESC
        """ 
        cursor.execute(query_comments, (itinerary_id,))
        comments = cursor.fetchall()

        query_saved = "SELECT 1 FROM saved_itineraries WHERE user_id = %s AND itinerary_id = %s" 
        cursor.execute(query_saved, (user_id, itinerary_id))
        is_saved = cursor.fetchone() is not None

        response_data = {
            "info": {**info, "is_saved_by_user": is_saved},
            "locations": locations,
            "comments": comments
        }
        return JSONResponse(content=json.loads(json.dumps(FullItineraryDetails(**response_data).model_dump(), default=json_converter)))

    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn chi tiết: {err}")
        raise HTTPException(status_code=500, detail="Lỗi CSDL khi lấy chi tiết.")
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
def get_all_groups(
    # (MỚI) Thêm tham số Query cho bộ lọc
    filter_gender: Optional[str] = Query(None) 
):
    print(f"ItineraryService (8004): Đang lấy danh sách nhóm, filter_gender={filter_gender}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # (SỬA) Xây dựng câu query và tham số một cách linh động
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
        
        # (MỚI) Thêm logic lọc
        if filter_gender and filter_gender != 'any':
            base_query += " AND g.filter_gender = %s"
            params.append(filter_gender)
            
        base_query += " ORDER BY g.created_at DESC"
        
        cursor.execute(base_query, tuple(params)) # (SỬA) Gửi params vào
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

# --- API 7: UC08 - Lấy danh sách các nhóm ---
@itinerary_app.get("/itinerary/groups")
def get_all_groups():
    print(f"ItineraryService (8004): Đang lấy danh sách tất cả nhóm 'waiting' và 'started'.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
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
            ORDER BY g.created_at DESC
        """
        cursor.execute(query)
        groups = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(groups, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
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
            -- (SỬA) Không lấy nhóm đã đóng hoặc bị treo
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
        
        # (MỚI) Lấy thông tin lộ trình (nếu có)
        locations = []
        if group['itinerary_id']:
            locations_query = """
                SELECT loc.*, il.order_index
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
            "locations": locations # (MỚI) Trả về danh sách địa điểm
        }, default=json_converter)))
    finally:
        cursor.close()
        conn.close()

# --- API 12: UC09 - Contributor thêm địa điểm mới ---
@itinerary_app.post("/itinerary/destinations/add")
def add_new_destination(
    payload: AddDestinationRequest,
    contributor_id: int = Query(...)
):
    print(f"ItineraryService: Contributor {contributor_id} đang thêm địa điểm '{payload.name}'")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    query = """
        INSERT INTO locations 
        (name, description, latitude, longitude, estimated_cost, estimated_duration_hours, 
         category, contributor_id, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'pending_approval')
    """
    try:
        cursor.execute(query, (
            payload.name,
            payload.description,
            payload.latitude,
            payload.longitude,
            payload.estimated_cost,
            payload.estimated_duration_hours,
            payload.category,
            contributor_id
        ))
        conn.commit()
        return {"status": "success", "message": "Đã gửi địa điểm chờ duyệt!"}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL khi thêm địa điểm: {err}")
    finally:
        cursor.close()
        conn.close()

# --- API 13: UC12 - Admin lấy danh sách địa điểm chờ duyệt ---
@itinerary_app.get("/itinerary/admin/pending-locations")
def get_pending_locations(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy danh sách chờ duyệt.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
            SELECT loc.*, u.username AS contributor_username
            FROM locations loc
            JOIN users u ON loc.contributor_id = u.id
            WHERE loc.status = 'pending_approval'
            ORDER BY loc.created_at ASC
        """
        cursor.execute(query)
        locations = cursor.fetchall()
        return JSONResponse(content=json.loads(json.dumps(locations, default=json_converter)))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 14: UC12 - Admin duyệt/từ chối địa điểm (Thêm Tích Điểm) ===
@itinerary_app.post("/itinerary/admin/review-location")
def review_location(payload: ReviewLocationRequest, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang duyệt location {payload.location_id}")
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        if payload.action == 'approve':
            new_status = 'active'
        elif payload.action == 'reject':
            new_status = 'rejected'
        else:
            raise HTTPException(status_code=400, detail="Hành động không hợp lệ.")
            
        query = "UPDATE locations SET status = %s WHERE id = %s AND status = 'pending_approval'"
        cursor.execute(query, (new_status, payload.location_id))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm đang chờ duyệt với ID này.")
        
        # (MỚI) Tích điểm nếu 'approve'
        if payload.action == 'approve':
            # Lấy contributor_id từ địa điểm
            cursor.execute("SELECT contributor_id FROM locations WHERE id = %s", (payload.location_id,))
            result = cursor.fetchone()
            if result:
                contributor_id = result[0]
                # Thưởng 10 điểm (ví dụ)
                cursor.execute(
                    "UPDATE users SET contribution_points = contribution_points + 10 WHERE id = %s",
                    (contributor_id,)
                )

        conn.commit()
        return {"status": "success", "message": f"Đã {payload.action} địa điểm."}
        
    except mysql.connector.Error as err:
        conn.rollback(); raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally: cursor.close(); conn.close()

# === (MỚI) API 15: UC13 - Người dùng báo cáo bình luận ===
@itinerary_app.post("/itinerary/reports/comment")
def report_comment(payload: ReportCommentRequest, reporter_id: int = Query(...)):
    print(f"ItineraryService: User {reporter_id} đang báo cáo comment {payload.comment_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    #
    query = """
        INSERT INTO reports 
        (reporter_id, report_type, reported_comment_id, reason, status)
        VALUES (%s, 'comment', %s, %s, 'new')
        ON DUPLICATE KEY UPDATE reason = VALUES(reason) -- Nếu user báo cáo lại, cập nhật lý do
    """
    
    # (LƯU Ý: CSDL của bạn chưa có cột 'reported_comment_id'. 
    # Chúng ta sẽ dùng cột 'reported_user_id' để lưu tạm comment_id)
    # Tốt nhất là bạn nên thêm cột:
    # ALTER TABLE reports ADD COLUMN reported_comment_id INT NULL;
    
    # Code này giả định bạn dùng cột `reported_user_id` để lưu `comment_id`
    query_workaround = """
        INSERT INTO reports 
        (reporter_id, report_type, reported_user_id, reason, status)
        VALUES (%s, 'comment', %s, %s, 'new')
        ON DUPLICATE KEY UPDATE reason = VALUES(reason)
    """
    
    try:
        # Tạm thời dùng query_workaround
        cursor.execute(query_workaround, (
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

# === (MỚI) API 16: UC13 - Admin lấy danh sách bình luận bị báo cáo ===
@itinerary_app.get("/itinerary/admin/pending-comments")
def get_pending_comment_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy danh sách bình luận bị báo cáo.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Lấy các báo cáo 'comment' đang ở trạng thái 'new'
        query = """
            SELECT 
                r.id AS report_id,
                r.reason,
                r.reported_comment_id,
                c.content AS comment_content,
                u.username AS reporter_username
            FROM reports r
            JOIN comments c ON r.reported_comment_id = c.id
            JOIN users u ON r.reporter_id = u.id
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

# === (MỚI) API 17: UC13 - Admin xử lý báo cáo (Ẩn/Bỏ qua) ===
@itinerary_app.post("/itinerary/admin/review-comment")
def review_comment(payload: ReviewCommentRequest, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang xử lý báo cáo {payload.report_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        # Bước 1: Đánh dấu báo cáo là đã 'resolved' (đã xử lý)
        query_report = "UPDATE reports SET status = 'resolved' WHERE id = %s AND status = 'new'"
        cursor.execute(query_report, (payload.report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo này hoặc nó đã được xử lý.")

        # Bước 2: Nếu hành động là 'hide', thì ẩn bình luận đó
        if payload.action == 'hide':
            query_comment = "UPDATE comments SET status = 'hidden' WHERE id = %s"
            cursor.execute(query_comment, (payload.comment_id,))
        
        # Nếu action là 'dismiss', chúng ta không làm gì bình luận, chỉ đóng báo cáo.
        
        conn.commit()
        return {"status": "success", "message": "Đã xử lý báo cáo."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 18: UC14/UC11 - Người dùng báo cáo (Tách logic) ===
@itinerary_app.post("/itinerary/reports/create")
def create_report(payload: ReportPayload, reporter_id: int = Query(...)):
    print(f"ItineraryService: User {reporter_id} đang gửi báo cáo (type: {payload.report_type}).")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    # (SỬA) Chỉ kiểm tra tư cách thành viên nếu báo cáo là 'group' hoặc 'user'
    if payload.report_type in ['group', 'user']:
        check_query = "SELECT 1 FROM group_members WHERE user_id = %s AND group_id = %s"
        cursor.execute(check_query, (reporter_id, payload.group_id))
        if not cursor.fetchone():
            raise HTTPException(status_code=403, detail="Bạn phải là thành viên của nhóm để báo cáo.")

    query = """
        INSERT INTO reports 
        (reporter_id, report_type, group_id, reported_user_id, location_id, reason, status)
        VALUES (%s, %s, %s, %s, %s, %s, 'new')
        ON DUPLICATE KEY UPDATE reason = VALUES(reason)
    """
    try:
        # (SỬA) Thêm 'location_id' vào câu query
        # Backend CSDL của bạn đã có cột location_id
        location_id = payload.location_id if payload.report_type == 'location' else None
        
        cursor.execute(query, (
            reporter_id,
            payload.report_type,
            payload.group_id, # Sẽ là NULL nếu báo cáo location
            payload.reported_user_id, # Sẽ là NULL nếu báo cáo location/group
            location_id, # (MỚI)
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

# === (MỚI) API 19: UC14 - Admin lấy danh sách báo cáo Nhóm/User ===
@itinerary_app.get("/itinerary/admin/pending-group-reports")
def get_pending_group_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy báo cáo nhóm.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Lấy các báo cáo 'group' hoặc 'user' đang ở trạng thái 'new'
        query = """
            SELECT 
                r.id AS report_id,
                r.report_type,
                r.reason,
                r.group_id,
                g.group_name,
                r.reported_user_id,
                u_reporter.username AS reporter_username,
                u_reported.username AS reported_username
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

# === (MỚI) API 20: UC14 - Admin xử lý báo cáo Nhóm/User ===
@itinerary_app.post("/itinerary/admin/review-group-report")
def review_group_report(payload: ReviewGroupReportPayload, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang xử lý báo cáo nhóm {payload.report_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        # Bước 1: Đánh dấu báo cáo là đã 'resolved'
        query_report = "UPDATE reports SET status = 'resolved' WHERE id = %s AND status = 'new'"
        cursor.execute(query_report, (payload.report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo này hoặc nó đã được xử lý.")

        # Bước 2: Nếu hành động là 'suspend' (treo nhóm)
        if payload.action == 'suspend':
            query_group = "UPDATE groups SET status = 'suspended' WHERE id = %s"
            cursor.execute(query_group, (payload.group_id,))
        
        conn.commit()
        return {"status": "success", "message": "Đã xử lý báo cáo vi phạm."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 21: UC11 - Admin lấy danh sách báo cáo Địa điểm ===
@itinerary_app.get("/itinerary/admin/pending-location-reports")
def get_pending_location_reports(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy báo cáo địa điểm.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Lấy các báo cáo 'location' đang ở trạng thái 'new'
        query = """
            SELECT 
                r.id AS report_id,
                r.reason,
                r.location_id,
                l.name AS location_name,
                u.username AS reporter_username
            FROM reports r
            JOIN locations l ON r.location_id = l.id
            JOIN users u ON r.reporter_id = u.id
            WHERE r.report_type = 'location' AND r.status = 'new'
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

# === (MỚI) API 22: UC11 - Admin xử lý báo cáo Địa điểm ===
@itinerary_app.post("/itinerary/admin/review-location-report")
def review_location_report(payload: ReviewLocationReportPayload, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang xử lý báo cáo địa điểm {payload.report_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    try:
        conn.start_transaction()
        
        # Bước 1: Đánh dấu báo cáo là đã 'resolved'
        query_report = "UPDATE reports SET status = 'resolved' WHERE id = %s AND status = 'new'"
        cursor.execute(query_report, (payload.report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo này hoặc nó đã được xử lý.")

        # Bước 2: Nếu hành động là 'hide' (ẩn địa điểm)
        if payload.action == 'hide':
            # Chúng ta sẽ đặt status của địa điểm là 'rejected'
            query_loc = "UPDATE locations SET status = 'rejected' WHERE id = %s"
            cursor.execute(query_loc, (payload.location_id,))
        
        # Nếu là 'dismiss', chỉ cần đóng báo cáo (đã làm ở Bước 1)
        
        conn.commit()
        return {"status": "success", "message": "Đã xử lý báo cáo địa điểm."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 23: UC10 - Lấy thông tin 1 địa điểm (để điền form) ===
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

# === (MỚI) API 24: UC10 - Contributor gửi đề xuất chỉnh sửa ===
@itinerary_app.post("/itinerary/destinations/suggest-edit")
def suggest_location_edit(payload: SuggestEditPayload, suggester_id: int = Query(...)):
    print(f"ItineraryService: User {suggester_id} đang đề xuất sửa location {payload.location_id}")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor()
    
    query = """
        INSERT INTO location_edit_suggestions
        (location_id, suggester_id, name, description, address, category, 
         estimated_cost, estimated_duration_hours, latitude, longitude, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
    """
    
    try:
        cursor.execute(query, (
            payload.location_id,
            suggester_id,
            payload.name,
            payload.description,
            payload.address,
            payload.category,
            payload.estimated_cost,
            payload.estimated_duration_hours,
            payload.latitude,
            payload.longitude
        ))
        conn.commit()
        return {"status": "success", "message": "Đã gửi đề xuất chỉnh sửa."}
        
    except mysql.connector.Error as err:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally:
        cursor.close()
        conn.close()

# === (MỚI) API 25: UC10 - Admin lấy danh sách đề xuất chỉnh sửa ===
@itinerary_app.get("/itinerary/admin/pending-edit-suggestions")
def get_pending_edit_suggestions(admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang lấy danh sách đề xuất chỉnh sửa.")
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = """
            SELECT 
                sug.id AS suggestion_id,
                sug.location_id,
                loc.name AS original_name,
                u.username AS suggester_username,
                /* (Lấy các trường được đề xuất) */
                sug.name AS suggested_name,
                sug.description AS suggested_description,
                sug.address AS suggested_address,
                sug.category AS suggested_category,
                sug.estimated_cost AS suggested_cost,
                sug.estimated_duration_hours AS suggested_duration
            FROM location_edit_suggestions sug
            JOIN locations loc ON sug.location_id = loc.id
            JOIN users u ON sug.suggester_id = u.id
            WHERE sug.status = 'pending'
            ORDER BY sug.created_at ASC
        """
        cursor.execute(query)
        suggestions = cursor.fetchall()
        
        # (MỚI) Xử lý để tạo tóm tắt cho Frontend
        for sug in suggestions:
            changes = []
            if sug.get('suggested_name'): changes.append(f"Tên: {sug['suggested_name']}")
            if sug.get('suggested_description'): changes.append("Mô tả")
            if sug.get('suggested_address'): changes.append("Địa chỉ")
            if sug.get('suggested_category'): changes.append(f"Loại: {sug['suggested_category']}")
            if sug.get('suggested_cost') is not None: changes.append(f"Chi phí: {sug['suggested_cost']}")
            if sug.get('suggested_duration') is not None: changes.append(f"Giờ: {sug['suggested_duration']}")
            sug['changes_summary'] = ", ".join(changes) if changes else "Không có thay đổi"

        return JSONResponse(content=json.loads(json.dumps(suggestions, default=json_converter)))
        
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# === (SỬA) API 26: UC10 - Admin duyệt đề xuất chỉnh sửa (Thêm Tích Điểm) ===
@itinerary_app.post("/itinerary/admin/review-edit-suggestion")
def review_edit_suggestion(payload: ReviewEditSuggestionPayload, admin_id: int = Query(...)):
    print(f"ItineraryService: Admin {admin_id} đang xử lý đề xuất {payload.suggestion_id}")
    conn = get_db_connection()
    if conn is None: raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    cursor = conn.cursor(dictionary=True) 
    
    try:
        conn.start_transaction()
        
        if payload.action == 'approve': new_status = 'approved'
        else: new_status = 'rejected'
            
        query_suggestion = "UPDATE location_edit_suggestions SET status = %s WHERE id = %s AND status = 'pending'"
        
        cursor_update_status = conn.cursor()
        cursor_update_status.execute(query_suggestion, (new_status, payload.suggestion_id))
        
        if cursor_update_status.rowcount == 0:
            cursor_update_status.close()
            raise HTTPException(status_code=404, detail="Không tìm thấy đề xuất này hoặc nó đã được xử lý.")
        cursor_update_status.close()

        # Lấy chi tiết đề xuất (cần cho cả 2 trường hợp)
        cursor.execute("SELECT * FROM location_edit_suggestions WHERE id = %s", (payload.suggestion_id,))
        suggestion = cursor.fetchone()
        suggester_id = suggestion['suggester_id']

        if payload.action == 'approve':
            # (MỚI) Thưởng 5 điểm (ví dụ)
            cursor_update_points = conn.cursor()
            cursor_update_points.execute(
                "UPDATE users SET contribution_points = contribution_points + 5 WHERE id = %s",
                (suggester_id,)
            )
            cursor_update_points.close()

            # (Logic cũ) Cập nhật bảng locations
            update_fields = []
            params = []
            def add_to_update(field_name, value):
                if value is not None:
                    update_fields.append(f"{field_name} = %s")
                    params.append(value)
            
            add_to_update('name', suggestion['name'])
            add_to_update('description', suggestion['description'])
            add_to_update('address', suggestion['address'])
            add_to_update('category', suggestion['category'])
            add_to_update('estimated_cost', suggestion['estimated_cost'])
            add_to_update('estimated_duration_hours', suggestion['estimated_duration_hours'])
            add_to_update('latitude', suggestion['latitude'])
            add_to_update('longitude', suggestion['longitude'])

            if update_fields:
                params.append(payload.location_id)
                query_loc = f"UPDATE locations SET {', '.join(update_fields)} WHERE id = %s"
                
                cursor_update = conn.cursor()
                cursor_update.execute(query_loc, tuple(params))
                cursor_update.close()
        
        conn.commit()
        return {"status": "success", "message": "Đã xử lý đề xuất chỉnh sửa."}
        
    except mysql.connector.Error as err:
        conn.rollback(); raise HTTPException(status_code=500, detail=f"Lỗi CSDL: {err}")
    finally: cursor.close(); conn.close()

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
        # Nhờ CSDL có ON DELETE CASCADE, các thành viên (group_members) sẽ tự động bị xóa.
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
# CHAT NHÓM – FIX 422 – ĐÃ TEST 100% HOẠT ĐỘNG
# ==============================================================

class SendMessagePayload(BaseModel):
    message: str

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
        # Kiểm tra thành viên nhóm
        cursor.execute("SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
        if not cursor.fetchone():
            raise HTTPException(403, detail="Bạn không thuộc nhóm này.")

        # Lấy tin nhắn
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
        # Kiểm tra thành viên
        cursor.execute("SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
        if not cursor.fetchone():
            raise HTTPException(403, detail="Bạn không thuộc nhóm này.")

        # Gửi tin nhắn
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