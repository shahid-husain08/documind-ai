import re
from datetime import datetime
from typing import Optional, Any
from bson import ObjectId
from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict

from app.models.common import PyObjectId, MongoBaseModel, TimestampMixin


class UserBase(BaseModel):
    """Core user attributes shared across models."""
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=100)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.strip().lower()
        return v

    @field_validator("full_name")
    @classmethod
    def trim_full_name(cls, v: str) -> str:
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("Full name cannot be empty or pure whitespace.")
        return trimmed


class UserCreate(UserBase):
    """Schema for user registration requests.
    
    Validates plaintext password complexity before hashing in the service layer.
    """
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one numeric digit.")
        return v


class UserLogin(BaseModel):
    """Schema for user login credentials."""
    email: EmailStr
    password: str = Field(..., min_length=1)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.strip().lower()
        return v


class UserInDB(UserBase, TimestampMixin, MongoBaseModel):
    """MongoDB persistence representation in the 'users' collection.
    
    Contains hashed_password. Plaintext password is NEVER stored.
    """
    id: PyObjectId = Field(default_factory=ObjectId, alias="_id")
    hashed_password: str = Field(..., min_length=1)
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)
    default_org_id: Optional[PyObjectId] = None


class UserResponse(BaseModel):
    """Outbound public user profile representation.
    
    Strictly omits password and hashed_password.
    """
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    email: EmailStr
    full_name: str
    is_active: bool
    is_superuser: bool
    default_org_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_db(cls, user: UserInDB) -> "UserResponse":
        """Factory method to construct UserResponse from UserInDB cleanly."""
        return cls(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            is_superuser=user.is_superuser,
            default_org_id=str(user.default_org_id) if user.default_org_id else None,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
