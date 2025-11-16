from fastapi import APIRouter, Form, HTTPException, Depends
import requests
from Services.dependencies import get_contributor_user, get_current_user
from Services.models import AddDestinationPayload, SuggestEditPayload

router = APIRouter(prefix="/bff", tags=["Destinations"])

ITINERARY_SERVICE = "http://127.0.0.1:8004"
MAP_SERVICE = "http://127.0.0.1:8003"

@router.post("/geocode")
def bff_geocode(
    address: str = Form(...),
    current_user: dict = Depends(get_contributor_user)
):
    print(f"Gateway: Contributor '{current_user['username']}' đang geocode địa chỉ: {address}")
    try:
        res = requests.post(
            f"{MAP_SERVICE}/map/geocode", 
            json={"address": address}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Map service (8003) không hoạt động.")

@router.post("/destinations/add")
def bff_add_destination(
    payload: AddDestinationPayload,
    current_user: dict = Depends(get_contributor_user)
):
    print(f"Gateway: Contributor '{current_user['username']}' đang thêm địa điểm: {payload.name}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/destinations/add",
            params={'contributor_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/locations/{location_id}")
def bff_get_location_details(location_id: int, current_user: dict = Depends(get_contributor_user)):
    print(f"Gateway: Contributor '{current_user['username']}' đang lấy chi tiết location {location_id}.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/locations/{location_id}"
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/destinations/suggest-edit")
def bff_suggest_location_edit(
    payload: SuggestEditPayload,
    current_user: dict = Depends(get_contributor_user)
):
    print(f"Gateway: Contributor '{current_user['username']}' đang đề xuất sửa location {payload.location_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/destinations/suggest-edit",
            params={'suggester_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")