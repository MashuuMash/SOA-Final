from fastapi import APIRouter, HTTPException, Depends, Body
import requests
from Services.dependencies import get_moderator_user
from Services.models import (
    ReviewLocationPayload, ReviewReviewPayload, ReviewGroupReportPayload,
    ReviewLocationReportPayload, ReviewEditSuggestionPayload, UpdateRolePayload
)

# Prefix chung là /bff/admin, nên các route con chỉ cần /pending-..., /review-...
router = APIRouter(prefix="/bff/admin", tags=["Moderator"])

ITINERARY_SERVICE = "http://127.0.0.1:8004"
AUTH_SERVICE = "http://127.0.0.1:8001"

# ==========================================
# 1. REPORT MANAGEMENT (QUẢN LÝ BÁO CÁO)
# ==========================================

@router.get("/all-reports")
def bff_get_all_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' lấy tất cả báo cáo.")
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/all-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- Báo cáo Nhóm (Group Reports) ---
@router.get("/pending-group-reports")
def bff_get_pending_group_reports(current_user: dict = Depends(get_moderator_user)):
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-group-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/review-group-report")
def bff_review_group_report(
    payload: ReviewGroupReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-group-report",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- Báo cáo Lộ trình (Itinerary Reports) ---
@router.get("/pending-itinerary-reports")
def bff_get_pending_itinerary_reports(current_user: dict = Depends(get_moderator_user)):
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-itinerary-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/review-itinerary-report")
def bff_review_itinerary_report(
    payload: dict = Body(...), # Dùng dict vì payload có thể linh hoạt
    current_user: dict = Depends(get_moderator_user)
):
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-itinerary-report",
            params={'admin_id': current_user['id']},
            json=payload
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

# --- Báo cáo Địa điểm (Location Reports) - ĐÂY LÀ PHẦN BẠN THIẾU ---
@router.get("/pending-location-reports")
def bff_get_pending_location_reports(current_user: dict = Depends(get_moderator_user)):
    try:
        res = requests.get(
            f"{ITINERARY_SERVICE}/itinerary/admin/pending-location-reports",
            params={'admin_id': current_user['id']}
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.post("/review-location-report")
def bff_review_location_report(
    payload: ReviewLocationReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/admin/review-location-report",
            params={'admin_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")


# ==========================================
# 2. COMMENT MANAGEMENT (QUẢN LÝ BÌNH LUẬN)
# ==========================================
@router.get("/pending-comments")
def bff_get_pending_comment_reports(current_user: dict = Depends(get_moderator_user)):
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


# ==========================================
# 3. OTHER APPROVALS (DUYỆT KHÁC)
# ==========================================

# Location Additions (Duyệt địa điểm mới thêm)
@router.get("/pending-locations")
def bff_get_pending_locations(current_user: dict = Depends(get_moderator_user)):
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

# Edit Suggestions (Duyệt đề xuất chỉnh sửa)
@router.get("/pending-edit-suggestions")
def bff_get_pending_edit_suggestions(current_user: dict = Depends(get_moderator_user)):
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