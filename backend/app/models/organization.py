from datetime import datetime
from typing import Optional, List
from bson import ObjectId
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict

from app.models.common import PyObjectId, MongoBaseModel, TimestampMixin, slugify


class OrgSettings(BaseModel):
    """Organization tenant limits and configurations."""
    max_file_size_mb: int = Field(default=25, ge=1, le=100)
    allowed_mime_types: List[str] = Field(
        default_factory=lambda: [
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain",
        ]
    )


class OrganizationBase(BaseModel):
    """Shared attributes for organizations."""
    name: str = Field(..., min_length=1, max_length=120)

    @field_validator("name")
    @classmethod
    def trim_name(cls, v: str) -> str:
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("Organization name cannot be empty or whitespace.")
        return trimmed


class OrganizationCreate(OrganizationBase):
    """Schema for creating a new tenant organization.
    
    Generates a deterministic candidate slug if omitted.
    Uniqueness is enforced at the database and service layer.
    """
    slug: Optional[str] = Field(default=None, max_length=140)

    @model_validator(mode="after")
    def populate_slug(self) -> "OrganizationCreate":
        if not self.slug:
            self.slug = slugify(self.name)
        else:
            self.slug = slugify(self.slug)
        return self


class OrganizationInDB(OrganizationBase, TimestampMixin, MongoBaseModel):
    """MongoDB persistence document in the 'organizations' collection."""
    id: PyObjectId = Field(default_factory=ObjectId, alias="_id")
    slug: str = Field(..., min_length=1, max_length=140)
    created_by: PyObjectId = Field(...)
    settings: OrgSettings = Field(default_factory=OrgSettings)


class OrganizationResponse(BaseModel):
    """Public organization profile representation."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    slug: str
    created_by: str
    settings: OrgSettings
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_db(cls, org: OrganizationInDB) -> "OrganizationResponse":
        return cls(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            created_by=str(org.created_by),
            settings=org.settings,
            created_at=org.created_at,
            updated_at=org.updated_at,
        )
