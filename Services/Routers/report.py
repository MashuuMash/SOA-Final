from fastapi import APIRouter, HTTPException, Depends
import requests
from Services.dependencies import get_current_user, get_moderator_user
from Services.models import ReportPayload, ReviewGroupReportPayload, ReviewLocationReportPayload

router = APIRouter(prefix="/bff", tags=["Reports"])

ITINERARY_SERVICE = "http://127.0.0.1:8004"

@router.post("/reports/create")
def bff_create_report(
    payload: ReportPayload,
    current_user: dict = Depends(get_current_user)
):
    print(f"Gateway: User '{current_user['username']}' đang gửi báo cáo (type: {payload.report_type}).")
    try:
        res = requests.post(
            f"{ITINERARY_SERVICE}/itinerary/reports/create",
            params={'reporter_id': current_user['id']},
            json=payload.model_dump()
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.json().get("detail"))
        return res.json()
    except requests.ConnectionError:
        raise HTTPException(status_code=503, detail="Itinerary service (8004) không hoạt động.")

@router.get("/admin/pending-group-reports")
def bff_get_pending_group_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách báo cáo nhóm.")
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

@router.post("/admin/review-group-report")
def bff_review_group_report(
    payload: ReviewGroupReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý báo cáo nhóm: {payload.report_id}")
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

@router.get("/admin/pending-location-reports")
def bff_get_pending_location_reports(current_user: dict = Depends(get_moderator_user)):
    print(f"Gateway: Admin '{current_user['username']}' đang lấy danh sách báo cáo địa điểm.")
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

@router.post("/admin/review-location-report")
def bff_review_location_report(
    payload: ReviewLocationReportPayload,
    current_user: dict = Depends(get_moderator_user)
):
    print(f"Gateway: Admin '{current_user['username']}' đang xử lý báo cáo địa điểm: {payload.report_id}")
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