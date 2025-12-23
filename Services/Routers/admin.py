from fastapi import APIRouter, HTTPException, Depends
import requests
from Services.dependencies import get_moderator_user
from Services.models import (
    ReviewLocationPayload, ReviewReviewPayload, ReviewGroupReportPayload,
    ReviewLocationReportPayload, ReviewEditSuggestionPayload, UpdateRolePayload
)

router = APIRouter(prefix="/bff/admin", tags=["Moderator"])

ITINERARY_SERVICE = "http://127.0.0.1:8004"
AUTH_SERVICE = "http://127.0.0.1:8001"

# Location Management
@router.get("/pending-locations")
def bff_get_pending_locations(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách chờ duyệt.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-locations",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/review-location")
def bff_review_location(
    payload: ReviewLocationPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang duyệt location: {payload.location_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-location",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# Comment Management
@router.get("/pending-comments")
def bff_get_pending_comment_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách báo cáo bình luận.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-comments",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/review-comment")
def bff_review_comment(
    payload: ReviewReviewPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý báo cáo: {payload.report_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-comment",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# Edit Suggestions Management
@router.get("/pending-edit-suggestions")
def bff_get_pending_edit_suggestions(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách đề xuất sửa.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-edit-suggestions",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/review-edit-suggestion")
def bff_review_edit_suggestion(
    payload: ReviewEditSuggestionPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý đề xuất: {payload.suggestion_id}")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-edit-suggestion",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# User Role Management
@router.get("/suggested-contributors")
def bff_get_suggested_contributors(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách gợi ý.")
    try:
        res = requests.get(
            f"{AUTH_SERVICE}/auth/admin/suggested-contributors",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")

@router.post("/update-role")
def bff_update_user_role(
    payload: UpdateRolePayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang cập nhật role cho user: {payload.user_id}")
    try:
        res = requests.post(
            f"{AUTH_SERVICE}/auth/admin/update-role",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Auth service (8001) không hoạt động.")