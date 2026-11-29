import json
from typing import Optional
import pytest
from bson import ObjectId
from pydantic import ValidationError, Field

from app.models.common import PyObjectId, MongoBaseModel, slugify
from app.models.user import UserCreate, UserLogin, UserInDB, UserResponse
from app.models.organization import OrganizationCreate, OrganizationInDB, OrganizationResponse, OrgSettings
from app.models.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceInDB, WorkspaceResponse
from app.models.membership import UserRole, MembershipCreate, MembershipInDB, MembershipResponse


# ==============================================================================
# 1. BSON ObjectId & Common Tests
# ==============================================================================

class DummyDoc(MongoBaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")


def test_object_id_validation_and_serialization():
    # 1. Valid hex string
    hex_id = "507f1f77bcf86cd799439011"
    doc1 = DummyDoc(_id=hex_id)
    assert isinstance(doc1.id, ObjectId)
    assert str(doc1.id) == hex_id
    assert doc1.model_dump(mode="json")["id"] == hex_id

    # 2. Existing ObjectId instance
    oid = ObjectId()
    doc2 = DummyDoc(id=oid)
    assert doc2.id == oid
    assert doc2.model_dump(by_alias=True)["_id"] == oid

    # 3. Invalid ObjectIds
    invalid_ids = ["not-an-id", "507f1f77bcf86cd79943901", "123456", "", 12345]
    for bad in invalid_ids:
        with pytest.raises(ValidationError):
            DummyDoc(_id=bad)


def test_deterministic_slugify():
    assert slugify("Acme Innovations, LLC") == "acme-innovations-llc"
    assert slugify("  DocuMind   AI  -- Enterprise!! ") == "documind-ai-enterprise"
    assert slugify("Alpha & Beta Corp.") == "alpha-beta-corp"


# ==============================================================================
# 2. User Models Tests
# ==============================================================================

def test_user_create_validation_and_email_normalization():
    # Email lowercase & whitespace trimming
    u = UserCreate(
        email="  SARAH.CHEN@ACME.COM  ",
        password="ValidPassword123!",
        full_name="  Sarah Chen  ",
    )
    assert u.email == "sarah.chen@acme.com"
    assert u.full_name == "Sarah Chen"


def test_user_create_password_complexity():
    valid = "ValidPassword123!"
    assert UserCreate(email="user@test.com", password=valid, full_name="User").password == valid

    # Too short (< 8 chars)
    with pytest.raises(ValidationError, match="at least 8 characters"):
        UserCreate(email="user@test.com", password="Pass1!", full_name="User")

    # Missing uppercase
    with pytest.raises(ValidationError, match="uppercase"):
        UserCreate(email="user@test.com", password="password123!", full_name="User")

    # Missing lowercase
    with pytest.raises(ValidationError, match="lowercase"):
        UserCreate(email="user@test.com", password="PASSWORD123!", full_name="User")

    # Missing digit
    with pytest.raises(ValidationError, match="numeric digit"):
        UserCreate(email="user@test.com", password="Password!", full_name="User")


def test_user_login_model():
    login = UserLogin(email="  Admin@DocuMind.ai ", password="SecretPassword123")
    assert login.email == "admin@documind.ai"
    assert login.password == "SecretPassword123"


def test_user_in_db_persistence_and_response_security():
    oid = ObjectId()
    org_oid = ObjectId()
    dummy_hash = "$2b$12$e80b8b8b8b8b8b8b8b8b8e80b8b8b8b8b8b8b8b8b8b8b8b8b8b8b"

    # UserInDB holds hashed_password
    user_db = UserInDB(
        _id=oid,
        email="dev@documind.ai",
        hashed_password=dummy_hash,
        full_name="Lead Developer",
        is_active=True,
        is_superuser=False,
        default_org_id=org_oid,
    )
    assert user_db.id == oid
    assert user_db.hashed_password == dummy_hash

    # CRITICAL: Verify UserResponse never exposes password or hashed_password
    resp = UserResponse.from_db(user_db)
    assert resp.id == str(oid)
    assert resp.default_org_id == str(org_oid)

    # Inspect dumped dictionaries and JSON
    dumped_dict = resp.model_dump()
    dumped_json = resp.model_dump_json()

    assert "hashed_password" not in dumped_dict
    assert "password" not in dumped_dict
    assert "hashed_password" not in dumped_json
    assert "password" not in dumped_json
    assert dummy_hash not in dumped_json
    assert "$2b$" not in dumped_json

    # Test constructing UserResponse from dict containing raw password fields
    malicious_payload = {
        "id": str(oid),
        "email": "dev@documind.ai",
        "full_name": "Lead Developer",
        "is_active": True,
        "is_superuser": False,
        "password": "RawPassword123!",
        "hashed_password": dummy_hash,
        "created_at": user_db.created_at,
        "updated_at": user_db.updated_at,
    }
    safe_resp = UserResponse(**malicious_payload)
    safe_json = safe_resp.model_dump_json()
    assert "RawPassword123!" not in safe_json
    assert dummy_hash not in safe_json


# ==============================================================================
# 3. Organization Models Tests
# ==============================================================================

def test_organization_create_and_slug_generation():
    # Auto-generates slug
    org1 = OrganizationCreate(name="Acme Innovations, LLC")
    assert org1.name == "Acme Innovations, LLC"
    assert org1.slug == "acme-innovations-llc"

    # Preserves explicit custom slug and cleans it
    org2 = OrganizationCreate(name="Acme Inc", slug="Custom Acme Slug 2026")
    assert org2.slug == "custom-acme-slug-2026"

    # Rejects empty name
    with pytest.raises(ValidationError):
        OrganizationCreate(name="   ")


def test_organization_in_db_and_response():
    oid = ObjectId()
    user_oid = ObjectId()

    org_db = OrganizationInDB(
        _id=oid,
        name="Acme Corp",
        slug="acme-corp",
        created_by=user_oid,
        settings=OrgSettings(max_file_size_mb=30),
    )
    assert org_db.settings.max_file_size_mb == 30
    assert "application/pdf" in org_db.settings.allowed_mime_types

    resp = OrganizationResponse.from_db(org_db)
    assert resp.id == str(oid)
    assert resp.created_by == str(user_oid)
    assert resp.settings.max_file_size_mb == 30


# ==============================================================================
# 4. Workspace Models Tests
# ==============================================================================

def test_workspace_create_and_validation():
    ws = WorkspaceCreate(name="  Legal & Compliance  ", description="  Contracts  ")
    assert ws.name == "Legal & Compliance"
    assert ws.description == "Contracts"

    with pytest.raises(ValidationError, match="empty or whitespace"):
        WorkspaceCreate(name="    ")


def test_workspace_update_partial_semantics():
    # 1. Reject empty update
    with pytest.raises(ValidationError, match="At least one field"):
        WorkspaceUpdate()

    # 2. Update name only
    up1 = WorkspaceUpdate(name="New Workspace Name")
    assert up1.model_fields_set == {"name"}
    assert up1.to_update_dict() == {"name": "New Workspace Name"}

    # 3. Explicitly clear description to None
    up2 = WorkspaceUpdate(description=None)
    assert up2.model_fields_set == {"description"}
    assert up2.to_update_dict() == {"description": None}

    # 4. Reject setting name to None
    with pytest.raises(ValidationError, match="cannot be null"):
        WorkspaceUpdate(name=None)

    # 5. Reject setting name to whitespace
    with pytest.raises(ValidationError, match="empty or whitespace"):
        WorkspaceUpdate(name="   ")


def test_workspace_in_db_and_response():
    oid = ObjectId()
    org_oid = ObjectId()
    user_oid = ObjectId()

    ws_db = WorkspaceInDB(
        _id=oid,
        org_id=org_oid,
        name="Engineering Docs",
        created_by=user_oid,
    )
    resp = WorkspaceResponse.from_db(ws_db)
    assert resp.id == str(oid)
    assert resp.org_id == str(org_oid)
    assert resp.created_by == str(user_oid)
    assert resp.description is None


# ==============================================================================
# 5. Membership Models & RBAC Tests
# ==============================================================================

def test_membership_roles_and_validation():
    # Verify exact UserRole enum values
    assert UserRole.OWNER.value == "Owner"
    assert UserRole.ADMIN.value == "Admin"
    assert UserRole.MEMBER.value == "Member"
    assert UserRole.VIEWER.value == "Viewer"

    user_oid = ObjectId()
    ws_oid = ObjectId()

    # Org-wide membership (workspace_id is None)
    m1 = MembershipCreate(user_id=user_oid, role=UserRole.ADMIN)
    assert m1.role == UserRole.ADMIN
    assert m1.workspace_id is None

    # Workspace-scoped membership
    m2 = MembershipCreate(user_id=user_oid, role=UserRole.VIEWER, workspace_id=ws_oid)
    assert m2.workspace_id == ws_oid

    # Rejection of invalid role
    with pytest.raises(ValidationError):
        MembershipCreate(user_id=user_oid, role="SuperUser")


def test_membership_in_db_and_response():
    oid = ObjectId()
    org_oid = ObjectId()
    user_oid = ObjectId()
    ws_oid = ObjectId()

    m_db = MembershipInDB(
        _id=oid,
        org_id=org_oid,
        user_id=user_oid,
        role=UserRole.MEMBER,
        workspace_id=ws_oid,
    )
    resp = MembershipResponse.from_db(m_db)
    assert resp.id == str(oid)
    assert resp.org_id == str(org_oid)
    assert resp.user_id == str(user_oid)
    assert resp.role == UserRole.MEMBER
    assert resp.workspace_id == str(ws_oid)
