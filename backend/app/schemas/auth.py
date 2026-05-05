"""认证 Schema"""

from pydantic import BaseModel
from typing import Optional


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Optional["UserResponse"] = None


class RegisterRequest(BaseModel):
    username: str
    password: str
    email: str = ""


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str


TokenResponse.model_rebuild()
