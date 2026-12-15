"""Request and response models."""
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    role: Literal["customer", "tailor"]


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    name: str


class RefreshIn(BaseModel):
    refresh_token: str


class OrderIn(BaseModel):
    tailor_id: int
    garment_type: str
    measurements: Dict[str, float]
    design_id: Optional[int] = None


class StatusIn(BaseModel):
    action: Literal["accept", "reject", "Cutting", "Stitching", "Ready", "Delivered"]
    reason: str = ""


class MessageIn(BaseModel):
    receiver_id: int
    text: str = Field(min_length=1, max_length=1000)


class ReviewIn(BaseModel):
    order_id: int
    rating: int = Field(ge=1, le=5)
    comment: str = ""


class TailorProfileIn(BaseModel):
    city: str = ""
    experience_years: int = 0
    categories: List[str] = []
    bio: str = ""
    prices: Dict[str, int] = {}
