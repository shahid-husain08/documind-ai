from datetime import datetime
from enum import Enum
from typing import Optional
from bson import ObjectId
from pydantic import BaseModel, Field, ConfigDict

from app.models.common import PyObjectId, MongoBaseModel, TimestampMixin


class UserRole(str, Enum):
    """Role-Based Access Control (RBAC) permitted roles.
    
    Directly matches the enum defined in database_schema.md.
    """
    OWNER = "Owner"
    ADMIN = "Admin"
    MEMBER = "Member"
    VIEWER = "Viewer"


class MembershipCreate(BaseModel):
    """Schema for inviting or binding a user to an organization or workspace."""
    user_id: PyObjectId
    role: UserRole = UserRole.MEMBER
    workspace_id: Optional[PyObjectId] = None


class MembershipUpdate(BaseModel):
    """Schema for updating a member's RBAC role."""
    role: UserRole


class MembershipInDB(MongoBaseModel, TimestampMixin):
    """MongoDB persistence document in the 'memberships' collection."""
    id: PyObjectId = Field(default_factory=ObjectId, alias="_id")
    org_id: PyObjectId = Field(...)
    user_id: PyObjectId = Field(...)
    role: UserRole = Field(...)
    workspace_id: Optional[PyObjectId] = None


class MembershipResponse(BaseModel):
    """Public representation of an active user membership."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    org_id: str
    user_id: str
    role: UserRole
    workspace_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_db(cls, m: MembershipInDB) -> "MembershipResponse":
        return cls(
            id=str(m.id),
            org_id=str(m.org_id),
            user_id=str(m.user_id),
            role=m.role,
            workspace_id=str(m.workspace_id) if m.workspace_id else None,
            created_at=m.created_at,
            updated_at=m.updated_at,
        )
