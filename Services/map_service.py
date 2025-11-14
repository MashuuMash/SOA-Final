import requests
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from fastapi.middleware.cors import CORSMiddleware

# --- 1. Cấu hình để đọc API Key từ file key.env ---
# pydantic-settings sẽ tự động tìm file .env hoặc key.env
# và load biến môi trường GOOGLE_MAPS_API_KEY
class Settings(BaseSettings):
    GOOGLE_MAPS_API_KEY: str

    class Config:
        env_file = "key.env" # Chỉ định file env của bạn

# Khởi tạo settings
# LƯU Ý: Nếu service báo lỗi không tìm thấy key, 
# hãy đảm bảo bạn chạy uvicorn từ thư mục gốc SOA-Final
try:
    settings = Settings()
    GOOGLE_API_KEY = settings.GOOGLE_MAPS_API_KEY
except Exception as e:
    print(f"!!! LỖI NGHIÊM TRỌNG: Không thể đọc GOOGLE_MAPS_API_KEY từ key.env")
    print(f"Kiểm tra xem file key.env có tồn tại và có đúng tên biến không.")
    print(f"Lỗi: {e}")
    GOOGLE_API_KEY = None # Sẽ thất bại nếu không có key

# --- 2. Khởi tạo FastAPI Service ---
map_app = FastAPI(title="Map Service")

map_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. Định nghĩa các URL của Google API ---
GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
PLACES_URL = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"
DIRECTIONS_URL = "https://maps.googleapis.com/maps/api/directions/json"

# --- 4. Định nghĩa các model Pydantic cho dữ liệu vào ---
class GeocodeRequest(BaseModel):
    address: str # Ví dụ: "145 Nguyễn Thị Thập, Q7"

class PlacesRequest(BaseModel):
    query: str # Ví dụ: "Dinh Độc Lập"

class DirectionsRequest(BaseModel):
    origin_place_id: str      # Dùng Place ID để chính xác nhất
    destination_place_id: str # Ví dụ: "place_id:ChIJ..."

# === ENDPOINT 1: GEOCODING (Xác thực địa chỉ vỉa hè) ===
@map_app.post("/map/geocode")
async def geocode_address(request_data: GeocodeRequest): # Giữ nguyên Pydantic model
    """
    Dùng cho UC09 (quán vỉa hè).
    Nhận một địa chỉ string và trả về tọa độ (lat, lng).
    """
    if not GOOGLE_API_KEY:
        raise HTTPException(status_code=500, detail="Google API Key không được cấu hình.")
        
    params = {
        'address': request_data.address, # Sử dụng Pydantic model
        'key': GOOGLE_API_KEY,
        'language': 'vi'
    }
    
    try:
        res = requests.get(GEOCODE_URL, params=params)
        data = res.json()
        
        if res.status_code == 200 and data['status'] == 'OK':
            # Lấy kết quả đầu tiên
            result = data['results'][0]
            location = result['geometry']['location'] # { 'lat': ..., 'lng': ... }
            formatted_address = result['formatted_address']
            
            return {
                "status": "success",
                "location": location,
                "formatted_address": formatted_address
            }
        else:
            # Nếu Google không tìm thấy địa chỉ
            raise HTTPException(status_code=404, detail=f"Không thể tìm thấy địa chỉ: {request_data.address}")
            
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Google Geocoding API: {e}")

# === ENDPOINT 2: PLACES SEARCH (Lấy địa điểm và caching) ===
@map_app.post("/map/places-search")
async def places_search(request_data: PlacesRequest):
    """
    Dùng cho UC03/UC09 (Tìm kiếm và Caching).
    Tìm một địa điểm bằng text query, trả về thông tin chi tiết và Place ID.
   
    """
    if not GOOGLE_API_KEY:
        raise HTTPException(status_code=500, detail="Google API Key không được cấu hình.")

    params = {
        'input': request_data.query,
        'inputtype': 'textquery',
        'fields': 'place_id,name,formatted_address,geometry/location', # Các trường cần lấy
        'key': GOOGLE_API_KEY,
        'language': 'vi'
    }

    try:
        res = requests.get(PLACES_URL, params=params)
        data = res.json()
        
        if res.status_code == 200 and data['status'] == 'OK':
            # Places API trả về một mảng 'candidates'
            candidate = data['candidates'][0]
            return {
                "status": "success",
                "place_id": candidate['place_id'],
                "name": candidate['name'],
                "location": candidate['geometry']['location'],
                "formatted_address": candidate['formatted_address']
            }
        else:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy địa điểm cho: {request_data.query}")
            
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Google Places API: {e}")

# === ENDPOINT 3: DIRECTIONS (Tính đường đi cho UC04/UC05) ===
@map_app.post("/map/directions")
async def get_directions(request_data: DirectionsRequest):
    """
    Dùng cho UC04/UC05 (Tính toán lộ trình).
    Tính thời gian và khoảng cách di chuyển thực tế.
    """
    if not GOOGLE_API_KEY:
        raise HTTPException(status_code=500, detail="Google API Key không được cấu hình.")
        
    params = {
        'origin': f"placeId:{request_data.origin_place_id}",
        'destination': f"placeId:{request_data.destination_place_id}",
        'mode': 'driving', # Giả định là lái xe (có thể thêm 'walking')
        'key': GOOGLE_API_KEY,
        'language': 'vi'
    }

    try:
        res = requests.get(DIRECTIONS_URL, params=params)
        data = res.json()
        
        if res.status_code == 200 and data['status'] == 'OK':
            route = data['routes'][0]['legs'][0] # Lấy chặng đầu tiên
            return {
                "status": "success",
                "distance_text": route['distance']['text'], # "1.5 km"
                "distance_meters": route['distance']['value'], # 1500
                "duration_text": route['duration']['text'], # "5 phút"
                "duration_seconds": route['duration']['value'] # 300
            }
        else:
            raise HTTPException(status_code=404, detail="Không thể tính toán đường đi.")
            
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Google Directions API: {e}")