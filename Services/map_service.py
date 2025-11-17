
import requests
from fastapi import FastAPI, HTTPException, Body, Path
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

# --- 1. Cấu hình để đọc API Key từ file key.env ---
class Settings(BaseSettings):
    MAP4D_API_KEY: str
    class Config:
        env_file = "key.env"

try:
    settings = Settings()
    MAP4D_API_KEY = settings.MAP4D_API_KEY
    if not MAP4D_API_KEY:
        raise Exception("MAP4D_API_KEY is empty")
except Exception as e:
    print(f"!!! LỖI NGHIÊM TRỌNG: Không thể đọc MAP4D_API_KEY từ key.env")
    print(f"Lỗi: {e}")
    MAP4D_API_KEY = None

# --- 2. Khởi tạo FastAPI Service ---
map_app = FastAPI(title="Map Service (Map4D v3.0)")
map_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. (SỬA) Định nghĩa các URL của Map4D v3.0 ---
GEOCODE_URL = "https://api.map4d.vn/sdk/v2/geocode"
TEXTSEARCH_URL = "https://api.map4d.vn/sdk/place/text-search"
AUTOSUGGEST_URL = "https://api.map4d.vn/sdk/autosuggest"
PLACEDETAIL_URL = "https://api.map4d.vn/sdk/place/detail/"

# --- 4. Định nghĩa các model Pydantic cho dữ liệu vào ---
class GeocodeRequest(BaseModel):
    address: str

class PlacesRequest(BaseModel):
    query: str

# === ENDPOINT 1: GEOCODING (Giữ nguyên) ===
@map_app.post("/map/geocode")
async def geocode_address(request_data: GeocodeRequest):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    params = { 'key': MAP4D_API_KEY, 'address': request_data.address }
    try:
        res = requests.get(GEOCODE_URL, params=params) 
        res.raise_for_status() 
        data = res.json()
        if data.get('result') and len(data['result']) > 0:
            result = data['result'][0]
            return {
                "status": "success",
                "location": result['location'],
                "formatted_address": result.get('address', 'Không có địa chỉ')
            }
        else:
            print(f"Map4D Geocode Error Response: {data}")
            raise HTTPException(status_code=404, detail=f"Không thể tìm thấy địa chỉ (Map4D): {request_data.address}")
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Map4D Geocoding API: {e}")

# === ENDPOINT 2: PLACES SEARCH (SỬA ĐỂ TRẢ VỀ 5) ===
@map_app.post("/map/places-search")
async def places_search(request_data: PlacesRequest):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    params = { 'key': MAP4D_API_KEY, 'text': request_data.query }
    try:
        res = requests.get(TEXTSEARCH_URL, params=params)
        res.raise_for_status()
        data = res.json()
        
        # (SỬA) Trả về danh sách 5 kết quả
        if data.get('result') and len(data['result']) > 0:
            results_list = []
            for candidate in data['result'][:5]: # Lấy 5 kết quả đầu
                results_list.append({
                    "place_id": candidate['id'], 
                    "name": candidate['name'],
                    "location": candidate['location'],
                    "formatted_address": candidate.get('address', 'Không có địa chỉ')
                })
            return results_list # Trả về DANH SÁCH
        else:
            print(f"Map4D TextSearch Error Response: {data}")
            raise HTTPException(status_code=404, detail=f"Không tìm thấy địa điểm cho (Map4D): {request_data.query}")
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Map4D Places API: {e}")

# === ENDPOINT 3: AUTOSUGGEST (Giữ nguyên) ===
@map_app.post("/map/autosuggest")
async def autosuggest(request_data: PlacesRequest): 
    # ... (Giữ nguyên code hàm này) ...
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    params = { 'key': MAP4D_API_KEY, 'text': request_data.query }
    try:
        res = requests.get(AUTOSUGGEST_URL, params=params)
        res.raise_for_status()
        data = res.json()
        if data.get('result'):
            return data['result']
        else:
            print(f"Map4D Autosuggest Error Response: {data}")
            return []
    except requests.RequestException as e:
        print(f"Lỗi Autosuggest: {e}")
        return []

# === (MỚI) ENDPOINT 4: PLACE DETAIL (Để lấy ảnh) ===
@map_app.get("/map/place-detail/{place_id}")
async def get_place_detail(place_id: str = Path(...)):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    
    # URL là .../sdk/place/detail/{id}?key=...
    url = f"{PLACEDETAIL_URL}{place_id}?key={MAP4D_API_KEY}"
    
    try:
        res = requests.get(url)
        res.raise_for_status()
        data = res.json()
        
        if data.get('result'):
            result = data['result']
            image_url = None
            # (MỚI) Lấy URL ảnh đầu tiên nếu có
            if result.get('photos') and len(result['photos']) > 0:
                image_url = result['photos'][0].get('url') #
                
            return {
                "place_id": result['id'],
                "name": result['name'],
                "description": result.get('description'), # Mô tả chi tiết
                "image_url": image_url
            }
        else:
            raise HTTPException(status_code=404, detail="Không tìm thấy chi tiết địa điểm (Map4D).")
            
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Map4D Place Detail API: {e}")