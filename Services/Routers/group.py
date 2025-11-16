from fastapi import APIRouter, HTTPException, Depends
from typing import Dict
import requests
from Services.dependencies import get_current_user
from Services.models import CreateGroupPayload

router = APIRouter(prefix="/bff", tags=["Groups"])

ITINERARY_SERVICE = "http://127.0.0.1:8004"

@router.post("/groups/create")
def bff_create_group_from_modal(
    payload: CreateGroupPayload,
    current_user: dict = Depends(get_current_user)
):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/create", params={'owner_id': current_user['id']}, json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/groups")
def bff_get_groups(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/groups/my-status")
def bff_get_my_group_status(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups/my-status", params={'user_id': current_user['id']})
        return res.json()
    except requests.ConnectionError:
        return {"in_group": False}

@router.post("/groups/join")
def bff_join_group(payload: Dict[str, int], current_user: dict = Depends(get_current_user)):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/join", params={'user_id': current_user['id']}, json=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

@router.post("/groups/leave")
def bff_leave_group(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.post(f"{ITINERARY_SERVICE}/itinerary/groups/leave", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")

@router.get("/groups/my-group-details")
def bff_get_my_group_details(current_user: dict = Depends(get_current_user)):
    try:
        res = requests.get(f"{ITINERARY_SERVICE}/itinerary/groups/my-group-details", params={'user_id': current_user['id']})
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Service unavailable")