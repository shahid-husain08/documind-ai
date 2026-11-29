import re
import unicodedata
from datetime import datetime, timezone
from typing import Annotated, Any
from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field, GetCoreSchemaHandler, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import core_schema


def validate_object_id(v: Any) -> ObjectId:
    """Validates that a value is a valid BSON ObjectId or a 24-character hexadecimal string."""
    if isinstance(v, ObjectId):
        return v
    if isinstance(v, str) and ObjectId.is_valid(v):
        return ObjectId(v)
    raise ValueError(f"Invalid BSON ObjectId: {v!r}. Must be an ObjectId or 24-character hex string.")


def serialize_object_id(v: ObjectId) -> str:
    """Serializes a BSON ObjectId to its 24-character string representation."""
    return str(v)


class _ObjectIdPydanticAnnotation:
    """Pydantic v2 core schema provider for bson.ObjectId.
    
    Allows any Pydantic BaseModel to use PyObjectId without requiring
    arbitrary_types_allowed=True. Handles BSON ObjectId and 24-char hex strings,
    and serializes to string during JSON serialization.
    """

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        _source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        from_str_schema = core_schema.chain_schema([
            core_schema.str_schema(),
            core_schema.no_info_plain_validator_function(validate_object_id),
        ])

        return core_schema.json_or_python_schema(
            json_schema=from_str_schema,
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(ObjectId),
                from_str_schema,
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(
                serialize_object_id,
                when_used="json-unless-none",
                return_schema=core_schema.str_schema(),
            ),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls, _core_schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return {"type": "string", "example": "507f1f77bcf86cd799439011"}


# Pydantic v2 compliant ObjectId annotation
PyObjectId = Annotated[ObjectId, _ObjectIdPydanticAnnotation]


def utc_now() -> datetime:
    """Returns current UTC timestamp with timezone awareness."""
    return datetime.now(timezone.utc)


def slugify(text: str) -> str:
    """Converts a raw string into a deterministic URL-friendly slug.
    
    Example: 'Acme Innovations, LLC' -> 'acme-innovations-llc'
    """
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text.lower()).strip()
    return re.sub(r"[-\s]+", "-", text)


class MongoBaseModel(BaseModel):
    """Base Pydantic model for MongoDB persistence documents.
    
    Configures alias population to bridge MongoDB '_id' and Python 'id'.
    """
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        extra="ignore",
    )


class TimestampMixin(BaseModel):
    """Provides UTC created_at and updated_at timestamp defaults."""
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
