from pydantic import BaseModel
from enum import Enum
from typing import Optional

class SaveFavoritePayload(BaseModel):
    itinerary_id: int

class PostReviewPayload(BaseModel):
    itinerary_id: int
    content: str
    rating: int

class ProfileUpdatePayload(BaseModel):
    fullname: str
    email: str
    phone: Optional[str] = None
    about_me: Optional[str] = None
    avatar_url: Optional[str] = None
    is_email_visible: bool
    is_phone_visible: bool

class GenderFilter(str, Enum):
    any = "any"
    male = "male"
    female = "female"

class CreateGroupPayload(BaseModel):
    group_name: str
    description: Optional[str] = None
    itinerary_id: Optional[int] = None
    filter_min_age: int = 18
    filter_gender: GenderFilter = GenderFilter.any
    filter_interests: Optional[str] = None
    filter_languages: Optional[str] = None

class AddDestinationPayload(BaseModel):
    name: str
    description: Optional[str] = None
    address: str
    category: str
    estimated_cost: float
    estimated_duration_hours: float

class ReviewLocationPayload(BaseModel):
    location_id: int
    action: str

class ReviewReviewPayload(BaseModel):
    report_id: int
    review_id: int
    action: str

class ReportPayload(BaseModel):
    report_type: str
    reason: str
    group_id: Optional[int] = None
    reported_user_id: Optional[int] = None
    location_id: Optional[int] = None
    itinerary_id: Optional[int] = None
    reported_review_id: Optional[int] = None

class ReviewGroupReportPayload(BaseModel):
    report_id: int
    group_id: int
    action: str

class ReviewLocationReportPayload(BaseModel):
    report_id: int
    location_id: int
    action: str

class SuggestEditPayload(BaseModel):
    location_id: int
    name: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    category: Optional[str] = None
    estimated_cost: Optional[float] = None
    estimated_duration_hours: Optional[float] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class ReviewEditSuggestionPayload(BaseModel):
    suggestion_id: int
    location_id: int
    action: str

class UpdateRolePayload(BaseModel):
    user_id: int
    new_role: str