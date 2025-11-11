from fastapi import FastAPI, Form, HTTPException, Body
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

# --- Pydantic Models (MỚI) cho JSON Request ---
class LocationInItinerary(BaseModel):
    location_id: int
    order_index: int #

class CreateItineraryRequest(BaseModel):
    user_id: int # Gateway sẽ thêm cái này
    name: str
    description: Optional[str] = None
    is_public: bool = False #
    locations: List[LocationInItinerary]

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

# --- Helpers (Không đổi) ---
def decimal_default_converter(o):
    if isinstance(o, decimal.Decimal): return float(o)
    raise TypeError

def convert_to_json(data):
    json_string = json.dumps(data, default=decimal_default_converter)
    return json.loads(json_string)

def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371
    lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# --- ENDPOINT 1: UC04 - Suggest Itinerary (Không đổi) ---
@itinerary_app.post("/itinerary/suggest")
def suggest_itinerary(duration: float = Form(...), budget: float = Form(...)):
    # ... (Giữ nguyên code của UC04) ...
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
        return JSONResponse(content=convert_to_json(final_locations))
    except mysql.connector.Error as err:
        print(f"Lỗi truy vấn: {err}")
        raise HTTPException(status_code=500, detail="Lỗi truy vấn CSDL.")
    finally:
        cursor.close()
        conn.close()

# --- ENDPOINT 2: UC03 - Search Destination (Không đổi) ---
@itinerary_app.post("/itinerary/search")
def search_destination(query: str = Form(...)):
    # ... (Giữ nguyên code của UC03) ...
    print(f"ItineraryService (8004): Nhận yêu cầu tìm kiếm: query={query}")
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
        """
        cursor.execute(query_db, (search_query,))
        locations_from_db = cursor.fetchall()
        
        if locations_from_db:
            print("Cache Hit: Tìm thấy địa điểm trong CSDL.")
            return JSONResponse(content=convert_to_json(locations_from_db))

        print("Cache Miss: Không tìm thấy. Đang gọi Map Service (Port 8003)...")
        try:
            res = requests.post(
                f"{MAP_SERVICE_URL}/map/places-search", # Gọi port 8003
                json={"query": query}
            )
            if res.status_code != 200:
                raise HTTPException(status_code=404, detail=f"Không tìm thấy địa điểm '{query}' từ Google.")
            place_data = res.json()
            query_insert = """
                INSERT INTO locations 
                (name, description, latitude, longitude, google_place_id, 
                 estimated_cost, estimated_duration_hours, category, status)
                VALUES (%s, %s, %s, %s, %s, 0, 1, 'other', 'active')
                ON DUPLICATE KEY UPDATE name=VALUES(name)
            """
            cursor.execute(query_insert, (
                place_data['name'],
                place_data.get('formatted_address', 'Địa điểm từ Google Maps'),
                place_data['location']['lat'],
                place_data['location']['lng'],
                place_data['place_id']
            ))
            conn.commit()
            print(f"Cache Miss: Đã lưu/cập nhật địa điểm '{place_data['name']}' vào CSDL.")
            cursor.execute(query_db, (f"%{place_data['name']}%",))
            new_location = cursor.fetchall()
            return JSONResponse(content=convert_to_json(new_location))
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

# === ENDPOINT 3 (MỚI): UC05/UC06 - Create Itinerary ===
@itinerary_app.post("/itinerary/create")
def create_itinerary(request: CreateItineraryRequest):
    """
    Tạo một lộ trình mới và lưu các địa điểm vào CSDL.
   
    """
    print(f"ItineraryService (8004): Nhận yêu cầu tạo lộ trình cho user_id={request.user_id}")
    
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Không thể kết nối CSDL.")
    
    cursor = conn.cursor()
    
    try:
        # Bắt đầu Transaction
        conn.start_transaction()
        
        # 1. Thêm vào bảng `itineraries`
        query_itinerary = """
            INSERT INTO itineraries (user_id, name, description, is_public)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query_itinerary, (
            request.user_id,
            request.name,
            request.description,
            request.is_public
        ))
        
        new_itinerary_id = cursor.lastrowid
        
        # 2. Thêm vào bảng `itinerary_locations`
        if request.locations:
            query_locations = """
                INSERT INTO itinerary_locations (itinerary_id, location_id, order_index)
                VALUES (%s, %s, %s)
            """
            # Tạo danh sách các tuple để chèn hàng loạt
            locations_data = [
                (new_itinerary_id, loc.location_id, loc.order_index) 
                for loc in request.locations
            ]
            cursor.executemany(query_locations, locations_data)
        
        # Kết thúc Transaction
        conn.commit()
        
        print(f"ItineraryService: Đã tạo thành công lộ trình ID: {new_itinerary_id}")
        return {"status": "success", "itinerary_id": new_itinerary_id}

    except mysql.connector.Error as err:
        conn.rollback() # Hoàn tác nếu có lỗi
        print(f"Lỗi khi tạo lộ trình: {err}")
        raise HTTPException(status_code=500, detail=f"Lỗi CSDL khi tạo lộ trình: {err}")
    
    finally:
        cursor.close()
        conn.close()