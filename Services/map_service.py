# (NỘI DUNG MỚI CHO: SOA-Final/Services/map_service.py - Quay về v2.0)

import requests
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

# --- 1. Cấu hình để đọc API Key từ file key.env ---
class Settings(BaseSettings):
    MAP4D_API_KEY: str # Vẫn đọc key từ key.env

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
map_app = FastAPI(title="Map Service (Map4D v2.0)")

map_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. (SỬA) Định nghĩa các URL của Map4D v2.0 ---
MAP4D_API_BASE = "https://api.map4d.vn/sdk/v2" 

# --- 4. Định nghĩa các model Pydantic cho dữ liệu vào ---
class GeocodeRequest(BaseModel):
    address: str

class PlacesRequest(BaseModel):
    query: str

# === ENDPOINT 1: GEOCODING (Map4D v2.0) ===
@map_app.post("/map/geocode")
async def geocode_address(request_data: GeocodeRequest):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    
    # (SỬA) API v2.0 dùng 'text' và 'count'
    params = {
        'text': request_data.address,
        'count': 1
    }
    # (SỬA) API v2.0 dùng 'x-api-key' header
    headers = {
        'x-api-key': MAP4D_API_KEY
    }
    
    try:
        res = requests.get(f"{MAP4D_API_BASE}/geocode", params=params, headers=headers)
        res.raise_for_status() 
        data = res.json()
        
        if data.get('code') == 'ok' and data.get('result') and len(data['result']) > 0:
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

# === ENDPOINT 2: PLACES SEARCH (Map4D v2.0) ===
@map_app.post("/map/places-search")
async def places_search(request_data: PlacesRequest):
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")

    params = {
        'text': request_data.query,
        'types': 'point' # Chỉ tìm địa điểm
    }
    headers = {
        'x-api-key': MAP4D_API_KEY
    }

    try:
        res = requests.get(f"{MAP4D_API_BASE}/textsearch", params=params, headers=headers)
        res.raise_for_status()
        data = res.json()
        
        if data.get('code') == 'ok' and data.get('result') and len(data['result']) > 0:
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

# === ENDPOINT 3
@map_app.post("/map/autosuggest")
async def autosuggest(request_data: PlacesRequest): # Dùng lại model PlacesRequest
    if not MAP4D_API_KEY:
        raise HTTPException(status_code=500, detail="Map4D API Key không được cấu hình.")
    
    params = {'text': request_data.query}
    headers = {'x-api-key': MAP4D_API_KEY}
    
    try:
        # (MỚI) Gọi đến endpoint /autosuggest của Map4D
        res = requests.get(f"{MAP4D_API_BASE}/autosuggest", params=params, headers=headers)
        res.raise_for_status()
        data = res.json()
        
        if data.get('code') == 'ok' and data.get('result'):
            # Chỉ trả về danh sách gợi ý
            return data['result']
        else:
            return [] # Trả về mảng rỗng nếu không có gợi ý
            
    except requests.RequestException as e:
        print(f"Lỗi Autosuggest: {e}")
        return []