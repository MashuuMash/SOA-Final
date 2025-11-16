# (NỘI DUNG MỚI HOÀN TOÀN CHO: SOA-Final/Services/map_service.py)
# ĐÃ SỬA LẠI ĐÚNG ENDPOINT (Thêm /map/ vào)

import requests
from fastapi import FastAPI, HTTPException, Body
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
# (SỬA LẠI LẦN NỮA ĐỂ BAO GỒM /map/ THEO TÀI LIỆU)
GEOCODE_URL = "https://api.map4d.vn/sdk/geocode"
TEXTSEARCH_URL = "https://api.map4d.vn/sdk/textsearch"
AUTOSUGGEST_URL = "https://api.map4d.vn/sdk/autosuggest"


# --- 4. Định nghĩa các model Pydantic cho dữ liệu vào ---
class GeocodeRequest(BaseModel):
    address: str

class PlacesRequest(BaseModel):
    query: str

# === ENDPOINT 1: GEOCODING ===
@map_app.post("/map/geocode")
async def geocode_address(request_data: GeocodeRequest):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    
    params = {
        'key': MAP4D_API_KEY,
        'address': request_data.address
    }
    
    try:
        res = requests.get(GEOCODE_URL, params=params) # (SỬA) Dùng URL mới
        res.raise_for_status() 
        data = res.json()
        
        if data.get('result') and len(data['result']) > 0:
            result = data['result'][0]
            location = result['location'] 
            formatted_address = result.get('address', 'Không có địa chỉ')
            
            return {
                "status": "success",
                "location": location,
                "formatted_address": formatted_address
            }
        else:
            print(f"Map4D Geocode Error Response: {data}")
            raise HTTPException(status_code=404, detail=f"Không thể tìm thấy địa chỉ (Map4D): {request_data.address}")
            
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Map4D Geocoding API: {e}")

# === ENDPOINT 2: PLACES SEARCH ===
@map_app.post("/map/places-search")
async def places_search(request_data: PlacesRequest):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")

    params = {
        'key': MAP4D_API_KEY,
        'text': request_data.query
    }

    try:
        res = requests.get(TEXTSEARCH_URL, params=params) # (SỬA) Dùng URL mới
        res.raise_for_status()
        data = res.json()
        
        if data.get('result') and len(data['result']) > 0:
            candidate = data['result'][0]
            return {
                "status": "success",
                "place_id": candidate['id'], 
                "name": candidate['name'],
                "location": candidate['location'],
                "formatted_address": candidate.get('address', 'Không có địa chỉ')
            }
        else:
            print(f"Map4D TextSearch Error Response: {data}")
            raise HTTPException(status_code=404, detail=f"Không tìm thấy địa điểm cho (Map4D): {request_data.query}")
            
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Lỗi kết nối đến Map4D Places API: {e}")

# === ENDPOINT 3: AUTOSUGGEST ===
@map_app.post("/map/autosuggest")
async def autosuggest(request_data: PlacesRequest): 
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    
    params = {
        'key': MAP4D_API_KEY,
        'text': request_data.query
    }
    
    try:
        res = requests.get(AUTOSUGGEST_URL, params=params) # (SỬA) Dùng URL mới
        res.raise_for_status()
        data = res.json()
        
        if data.get('result'):
            return data['result']
        else:
            # Đây là nơi in ra lỗi
            print(f"Map4D Autosuggest Error Response: {data}")
            return [] # Trả về mảng rỗng
            
    except requests.RequestException as e:
        print(f"Lỗi Autosuggest: {e}")
        return []