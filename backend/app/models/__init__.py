"""DocuMind AI Domain Models and Schemas Package."""

from app.models.common import PyObjectId, MongoBaseModel, TimestampMixin, slugify
from app.models.user import (
    UserBase,
    UserCreate,
    UserLogin,
    UserInDB,
    UserResponse,
)
from app.models.organization import (
    OrgSettings,
    OrganizationBase,
    OrganizationCreate,
    OrganizationInDB,
    OrganizationResponse,
)
from app.models.workspace import (
    WorkspaceBase,
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceInDB,
    WorkspaceResponse,
)
from app.models.membership import (
    UserRole,
    MembershipCreate,
    MembershipUpdate,
    MembershipInDB,
    MembershipResponse,
)

__all__ = [
    # Common
    "PyObjectId",
    "MongoBaseModel",
    "TimestampMixin",
    "slugify",
    # User
    "UserBase",
    "UserCreate",
    "UserLogin",
    "UserInDB",
    "UserResponse",
    # Organization
    "OrgSettings",
    "OrganizationBase",
    "OrganizationCreate",
    "OrganizationInDB",
    "OrganizationResponse",
    # Workspace
    "WorkspaceBase",
    "WorkspaceCreate",
    "WorkspaceUpdate",
    "WorkspaceInDB",
    "WorkspaceResponse",
    # Membership
    "UserRole",
    "MembershipCreate",
    "MembershipUpdate",
    "MembershipInDB",
    "MembershipResponse",
]
