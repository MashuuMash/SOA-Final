from fastapi import APIRouter, Form, HTTPException, Depends, Request
from typing import Optional
import requests
from Services.dependencies import get_current_user
from Services.models import SaveFavoritePayload, PostCommentPayload

router = APIRouter(prefix="/bff", tags=["Itinerary"])

ITINERARY_SERVICE = "http://127.0.0.1:8004"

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
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/create-itinerary")
async def bff_create_itinerary(
    request: Request, 
    current_user: dict = Depends(get_current_user)
):
    payload = await request.json()
    payload['user_id'] = current_user['id']
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/create", json=payload )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/get-public-itineraries")
def bff_get_public_itineraries(
    query: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    payload = {}
    if query: payload['query'] = query
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/get-public", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/find-location")
def bff_find_location(
    query: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    payload = { "query": query }
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/find-location", data=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/itinerary-details/{itinerary_id}")
def bff_get_itinerary_details(
    itinerary_id: int,
    current_user: dict = Depends(get_current_user)
):
    try:
        params = {'user_id': current_user['id']}
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/details/{itinerary_id}", params=params)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/save-favorite")
def bff_save_favorite(
    payload: SaveFavoritePayload,
    current_user: dict = Depends(get_current_user)
):
    json_payload = {"user_id": current_user['id'], "itinerary_id": payload.itinerary_id}
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/save-favorite", json=json_payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/post-comment")
def bff_post_comment(
    payload: PostCommentPayload,
    current_user: dict = Depends(get_current_user)
):
    json_payload = {"user_id": current_user['id'], "itinerary_id": payload.itinerary_id, "content": payload.content}
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/post-comment", json=json_payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/get-saved-itineraries")
def bff_get_my_saved_itineraries(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/get-saved-itineraries", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/user-created-itineraries/{username}")
def bff_get_user_created_itineraries(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/user-created-itineraries/{username}", params={'viewer_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")