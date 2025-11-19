from fastapi import APIRouter, Form, HTTPException, Depends, Request, UploadFile, File
from typing import Optional, List
import requests
from pydantic import BaseModel
from Services.dependencies import get_current_user
from Services.models import SaveFavoritePayload

router = APIRouter(prefix="/bff", tags=["Itinerary"])
ITINERARY_SERVICE = "http://127.0.0.1:8004"

class TrackCopyPayload(BaseModel):
    itinerary_id: int

@router.post("/suggest-itinerary")
def bff_suggest_itinerary(
    duration: float = Form(...),
    budget: float = Form(...),
    current_user: dict = Depends(get_current_user)
):
    payload = { "duration": duration, "budget": budget }
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/suggest", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.post("/create-itinerary")
async def bff_create_itinerary(
    request: Request, 
    current_user: dict = Depends(get_current_user)
):
    payload = await request.json()
    payload['user_id'] = current_user['id']
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/create", json=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.post("/get-public-itineraries")
def bff_get_public_itineraries(
    query: Optional[str] = Form(None),
    duration: Optional[float] = Form(None),
    budget: Optional[float] = Form(None),
    page: int = Form(1),
    current_user: dict = Depends(get_current_user)
):
    payload = { "page": page }
    if query: payload['query'] = query
    if duration is not None: payload['duration'] = duration
    if budget is not None: payload['budget'] = budget

    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/get-public", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.post("/find-location-db")
def bff_find_location_db(
    query: str = Form(...),
    category: Optional[str] = Form(None),
    max_cost: Optional[float] = Form(None),
    max_duration: Optional[float] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    payload = { "query": query }
    if category: payload["category"] = category
    if max_cost is not None: payload["max_cost"] = max_cost
    if max_duration is not None: payload["max_duration"] = max_duration

    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location-db", data=payload)
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")
    
@router.post("/find-location-api")
def bff_find_location_api(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location-api", data={"query": query})
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.get("/itinerary-details/{itinerary_id}")
def bff_get_itinerary_details(
    itinerary_id: int,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/details/{itinerary_id}", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.post("/save-favorite")
def bff_save_favorite(
    payload: SaveFavoritePayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/save-favorite", json={"user_id": current_user['id'], "itinerary_id": payload.itinerary_id})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.post("/post-review")
async def bff_post_review(request: Request, current_user: dict = Depends(get_current_user)):
    form = await request.form()
    
    # Chuyển tiếp dữ liệu và file sang Itinerary Service
    data = {
        "user_id": current_user['id'],
        "itinerary_id": form.get("itinerary_id"),
        "content": form.get("content"),
        "rating": form.get("rating")
    }
    uploaded_files = form.getlist("images")
    files_to_send = []
    for file in uploaded_files:
        if file.filename:
            files_to_send.append(("images", (file.filename, await file.read(), file.content_type)))
            
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/post-review", data=data, files=files_to_send)
        if res.status_code != 200:
             try: detail = res.json().get("detail")
             except: detail = f"Error {res.status_code}"
             raise HTTPException(status_code=res.status_code, detail=detail)
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.get("/get-saved-itineraries")
def bff_get_my_saved_itineraries(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/get-saved-itineraries", params={'user_id': current_user['id']})
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

@router.get("/user-created-itineraries/{username}")
def bff_get_user_created_itineraries(username: str, current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/user-created-itineraries/{username}", params={'viewer_id': current_user['id']})
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service không hoạt động.")

# [MỚI] API Track Copy để cộng điểm
@router.post("/track-copy")
def bff_track_copy(
    payload: TrackCopyPayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/track-copy", json=payload.model_dump())
        return res.json()
    except requests.ConnectionError:
        return {"status": "ignored"}