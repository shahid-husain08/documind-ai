from datetime import datetime
from typing import Optional, Any, Dict
from bson import ObjectId
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict

from app.models.common import PyObjectId, MongoBaseModel, TimestampMixin


class WorkspaceBase(BaseModel):
    """Shared workspace attributes."""
    name: str = Field(..., min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def trim_name(cls, v: str) -> str:
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("Workspace name cannot be empty or whitespace.")
        return trimmed

    @field_validator("description")
    @classmethod
    def trim_description(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.strip()
        return None


class WorkspaceCreate(WorkspaceBase):
    """Schema for workspace creation requests within an organization."""
    pass


class WorkspaceUpdate(BaseModel):
    """Schema for workspace partial updates.
    
    Rejects completely empty update payloads.
    Distinguishes between omitted fields and explicit null values via model_fields_set.
    """
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_partial_update(self) -> "WorkspaceUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for update.")

        if "name" in self.model_fields_set:
            if self.name is None:
                raise ValueError("Workspace name cannot be null.")
            trimmed = self.name.strip()
            if not trimmed:
                raise ValueError("Workspace name cannot be empty or whitespace.")
            self.name = trimmed

        if "description" in self.model_fields_set and self.description is not None:
            self.description = self.description.strip()

        return self

    def to_update_dict(self) -> Dict[str, Any]:
        """Extracts only explicitly set fields for atomic MongoDB $set operations."""
        return {field: getattr(self, field) for field in self.model_fields_set}


class WorkspaceInDB(MongoBaseModel, TimestampMixin):
    """MongoDB persistence document in the 'workspaces' collection."""
    id: PyObjectId = Field(default_factory=ObjectId, alias="_id")
    org_id: PyObjectId = Field(...)
    name: str = Field(..., min_length=1, max_length=80)
    description: Optional[str] = None
    created_by: PyObjectId = Field(...)


class WorkspaceResponse(BaseModel):
    """Public workspace profile representation."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    org_id: str
    name: str
    description: Optional[str] = None
    created_by: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_db(cls, ws: WorkspaceInDB) -> "WorkspaceResponse":
        return cls(
            id=str(ws.id),
            org_id=str(ws.org_id),
            name=ws.name,
            description=ws.description,
            created_by=str(ws.created_by),
            created_at=ws.created_at,
            updated_at=ws.updated_at,
        )
