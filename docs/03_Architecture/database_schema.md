# Database Schema & Vector Search Design — DocuMind AI

**Document Version:** 1.0.0  
**Database System:** MongoDB Atlas 7.0+ (M0 Free Tier to Dedicated M10+)  
**Driver:** Official PyMongo Async API (`from pymongo import AsyncMongoClient`, `pymongo>=4.9.0,<5.0.0`)  
**Status:** Approved for Implementation  

---

## 1. Multi-Tenant Data Architecture & Isolation Rules

DocuMind AI uses a **Pooled Multi-Tenant Database with Tenant Discriminator Keys**. 
Every document, chunk, conversation, message, and usage log collection includes an immutable `org_id` (and where applicable, `workspace_id`).

### Strict Tenant Isolation Rules
1. **Mandatory Predicate Injection:** Every query, aggregation, update, or vector search pipeline MUST include `{ "org_id": current_user.org_id }`.
2. **Compound Tenant Indexes:** All queryable collections maintain compound indexes starting with `org_id` to ensure indexed lookup performance and prevent accidental full collection scans.
3. **No Cross-Tenant Joins:** References across collections never cross `org_id` boundaries.
4. **Vector Search Tenant Pre-Filtering:** Vector searches specify `org_id` and `workspace_id` as indexed filter paths in the `$vectorSearch` pipeline.

---

## 2. Entity Relationship Overview

```mermaid
erDiagram
    USERS ||--o{ MEMBERSHIPS : has
    ORGANIZATIONS ||--o{ MEMBERSHIPS : contains
    ORGANIZATIONS ||--o{ WORKSPACES : owns
    WORKSPACES ||--o{ DOCUMENTS : stores
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : splits_into
    WORKSPACES ||--o{ CONVERSATIONS : holds
    CONVERSATIONS ||--o{ MESSAGES : contains
    ORGANIZATIONS ||--o{ USAGE_LOGS : tracks

    USERS {
        ObjectId _id PK
        string email UK
        string hashed_password
        string full_name
        bool is_active
        date created_at
    }

    ORGANIZATIONS {
        ObjectId _id PK
        string name
        string slug UK
        ObjectId created_by FK
        date created_at
    }

    WORKSPACES {
        ObjectId _id PK
        ObjectId org_id FK
        string name
        ObjectId created_by FK
        date created_at
    }

    MEMBERSHIPS {
        ObjectId _id PK
        ObjectId org_id FK
        ObjectId workspace_id FK
        ObjectId user_id FK
        string role
    }

    DOCUMENTS {
        ObjectId _id PK
        ObjectId org_id FK
        ObjectId workspace_id FK
        string title
        string status
        int page_count
        int chunk_count
        string storage_path
    }

    DOCUMENT_CHUNKS {
        ObjectId _id PK
        ObjectId document_id FK
        ObjectId org_id FK
        ObjectId workspace_id FK
        int chunk_index
        int page_number
        string content
        array embedding
    }

    CONVERSATIONS {
        ObjectId _id PK
        ObjectId org_id FK
        ObjectId workspace_id FK
        ObjectId document_id FK
        string title
    }

    MESSAGES {
        ObjectId _id PK
        ObjectId conversation_id FK
        ObjectId org_id FK
        string role
        string content
        array citations
    }
```

---

## 3. Detailed Collection Specifications

### 3.1 Collection: `users`
Stores user profile credentials and system-wide attributes.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `email` | String | Yes | Lowercase, unique, RFC 5322 regex validated. |
| `hashed_password` | String | Yes | bcrypt hash string (>= 12 salt rounds). Plaintext forbidden. |
| `full_name` | String | Yes | 1 to 100 characters, trimmed. |
| `is_active` | Boolean | Yes | Default `true`. Deactivated users cannot log in. |
| `is_superuser` | Boolean | Yes | Default `false`. Platform maintenance flag. |
| `default_org_id` | ObjectId | No | Reference to primary `organizations._id`. |
| `created_at` | Date | Yes | Default `$$NOW` (UTC). |
| `updated_at` | Date | Yes | Default `$$NOW` (UTC). |

**Indexes:**
```javascript
db.users.createIndex({ "email": 1 }, { unique: true });
db.users.createIndex({ "created_at": -1 });
```

---

### 3.2 Collection: `organizations`
Represents an enterprise tenant account.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `name` | String | Yes | Enterprise legal or company name (1 to 120 chars). |
| `slug` | String | Yes | Unique URL-friendly slug (e.g., `acme-corp`). |
| `created_by` | ObjectId | Yes | Reference to `users._id` (initial owner). |
| `settings` | Object | Yes | `{ "max_file_size_mb": 25, "allowed_mime_types": [...] }` |
| `created_at` | Date | Yes | Timestamp. |
| `updated_at` | Date | Yes | Timestamp. |

**Indexes:**
```javascript
db.organizations.createIndex({ "slug": 1 }, { unique: true });
db.organizations.createIndex({ "created_by": 1 });
```

---

### 3.3 Collection: `workspaces`
Logical sub-groupings within an organization (e.g., "Legal Workspace", "Q3 Finance").

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `org_id` | ObjectId | Yes | Reference to `organizations._id`. |
| `name` | String | Yes | Workspace display name (1 to 80 chars). |
| `description` | String | No | Optional notes. |
| `created_by` | ObjectId | Yes | Reference to `users._id`. |
| `created_at` | Date | Yes | Timestamp. |
| `updated_at` | Date | Yes | Timestamp. |

**Indexes:**
```javascript
db.workspaces.createIndex({ "org_id": 1, "name": 1 }, { unique: true });
```

---

### 3.4 Collection: `memberships`
Binds users to organizations and workspaces with defined RBAC roles.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `org_id` | ObjectId | Yes | Reference to `organizations._id`. |
| `workspace_id` | ObjectId | No | Scoped workspace (null if org-wide). |
| `user_id` | ObjectId | Yes | Reference to `users._id`. |
| `role` | String | Yes | Enum: `"Owner"`, `"Admin"`, `"Member"`, `"Viewer"`. |
| `created_at` | Date | Yes | Timestamp. |
| `updated_at` | Date | Yes | Timestamp. |

**Indexes:**
```javascript
db.memberships.createIndex(
  { "org_id": 1, "user_id": 1, "workspace_id": 1 }, 
  { unique: true }
);
db.memberships.createIndex({ "user_id": 1 });
```

---

### 3.5 Collection: `documents`
Tracks uploaded source files, parsing progress, and metadata.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `org_id` | ObjectId | Yes | Tenant isolation key. |
| `workspace_id` | ObjectId | Yes | Workspace boundary key. |
| `uploaded_by` | ObjectId | Yes | Reference to `users._id`. |
| `title` | String | Yes | Document display title. |
| `original_filename`| String | Yes | Original client file name (sanitized). |
| `file_type` | String | Yes | Enum: `"pdf"`, `"docx"`, `"txt"`. |
| `mime_type` | String | Yes | e.g. `application/pdf`. |
| `file_size_bytes` | Int64 | Yes | Byte size (max 26,214,400 bytes = 25MB). |
| `file_hash_sha256` | String | Yes | SHA-256 checksum to detect duplicate uploads. |
| `storage_path` | String | Yes | Storage URI (local disk path or object storage key). |
| `status` | String | Yes | Enum: `"PENDING"`, `"PROCESSING"`, `"COMPLETED"`, `"FAILED"`. |
| `page_count` | Int32 | No | Total extracted pages. |
| `chunk_count` | Int32 | No | Total generated chunks. |
| `processing_error` | String | No | Error details if status is `"FAILED"`. |
| `summary` | Object | No | `{ "text": string, "format": string, "created_at": date }` |
| `metadata` | Object | No | Key-value tags (e.g. `{ "category": "Contract", "year": 2024 }`). |
| `created_at` | Date | Yes | Upload timestamp. |
| `updated_at` | Date | Yes | Last modified timestamp. |

**Indexes:**
```javascript
db.documents.createIndex({ "org_id": 1, "workspace_id": 1, "status": 1 });
db.documents.createIndex({ "org_id": 1, "file_hash_sha256": 1 });
db.documents.createIndex({ "created_at": -1 });
```

---

### 3.6 Collection: `document_chunks` (Vector Store)
Stores segmented text passages alongside high-dimensional dense embeddings.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `document_id` | ObjectId | Yes | Reference to `documents._id`. |
| `org_id` | ObjectId | Yes | Tenant filter for Atlas Vector Search. |
| `workspace_id` | ObjectId | Yes | Workspace filter for Atlas Vector Search. |
| `chunk_index` | Int32 | Yes | 0-based sequential order within the document. |
| `page_number` | Int32 | Yes | Physical page number in the original file (1-based). |
| `content` | String | Yes | Chunk raw text passage (target ~512 tokens). |
| `token_count` | Int32 | Yes | Exact token length of the chunk text. |
| `embedding` | Array(Double)| Yes | Dense float vector (exactly **384 dimensions**). |
| `metadata` | Object | No | Extra headers, char offsets `{ "start_char": 0, "end_char": 1420 }`. |
| `created_at` | Date | Yes | Timestamp. |

**Standard Indexes:**
```javascript
db.document_chunks.createIndex({ "org_id": 1, "workspace_id": 1, "document_id": 1 });
db.document_chunks.createIndex({ "document_id": 1, "chunk_index": 1 });
```

---

### 3.7 Atlas Vector Search Index Specification

Create the following vector search index on the `document_chunks` collection in the MongoDB Atlas Web Console or CLI (Index Name: `vector_index_chunks`):

```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 384,
      "similarity": "cosine"
    },
    {
      "type": "filter",
      "path": "org_id"
    },
    {
      "type": "filter",
      "path": "workspace_id"
    },
    {
      "type": "filter",
      "path": "document_id"
    }
  ]
}
```

#### Vector Search Query Template:
```python
pipeline = [
    {
        "$vectorSearch": {
            "index": "vector_index_chunks",
            "path": "embedding",
            "queryVector": query_embedding_384_dims,
            "numCandidates": 50,
            "limit": 5,
            "filter": {
                "org_id": {"$eq": org_object_id},
                "workspace_id": {"$eq": workspace_object_id}
            }
        }
    },
    {
        "$project": {
            "_id": 1,
            "document_id": 1,
            "page_number": 1,
            "chunk_index": 1,
            "content": 1,
            "score": {"$meta": "vectorSearchScore"}
        }
    }
]
```

---

### 3.8 Collection: `conversations`
Maintains conversational chat sessions.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `org_id` | ObjectId | Yes | Tenant isolation key. |
| `workspace_id` | ObjectId | Yes | Workspace isolation key. |
| `created_by` | ObjectId | Yes | Reference to `users._id`. |
| `title` | String | Yes | Conversation title (e.g., "Q3 Financials Review"). |
| `document_id` | ObjectId | No | Null if conversation queries across entire workspace. |
| `created_at` | Date | Yes | Timestamp. |
| `updated_at` | Date | Yes | Timestamp. |

**Indexes:**
```javascript
db.conversations.createIndex({ "org_id": 1, "workspace_id": 1, "updated_at": -1 });
db.conversations.createIndex({ "created_by": 1 });
```

---

### 3.9 Collection: `messages`
Stores individual dialogue turns with citations and execution telemetry.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `conversation_id` | ObjectId | Yes | Reference to `conversations._id`. |
| `org_id` | ObjectId | Yes | Tenant isolation key. |
| `workspace_id` | ObjectId | Yes | Workspace isolation key. |
| `role` | String | Yes | Enum: `"user"`, `"assistant"`, `"system"`. |
| `content` | String | Yes | Full message text. |
| `citations` | Array(Object)| No | Verified source citations array: `[{ document_id, page_number, chunk_id, snippet }]` |
| `token_usage` | Object | No | `{ "prompt_tokens": 1240, "completion_tokens": 185, "total_tokens": 1425 }` |
| `latency_ms` | Int32 | No | Response generation duration in ms. |
| `created_at` | Date | Yes | Timestamp. |

**Indexes:**
```javascript
db.messages.createIndex({ "conversation_id": 1, "created_at": 1 });
```

---

### 3.10 Collection: `usage_logs`
Tracks system consumption for administrative audit and quotas.

| Field Name | BSON Type | Required | Description / Validation |
| :--- | :--- | :---: | :--- |
| `_id` | ObjectId | Yes | Primary key. |
| `org_id` | ObjectId | Yes | Tenant key. |
| `workspace_id` | ObjectId | No | Workspace key. |
| `user_id` | ObjectId | Yes | Requesting user. |
| `event_type` | String | Yes | Enum: `"query"`, `"embedding"`, `"upload"`, `"summary"`. |
| `tokens_used` | Int32 | Yes | Consumed prompt + completion tokens. |
| `latency_ms` | Int32 | Yes | Elapsed duration. |
| `status` | String | Yes | Enum: `"SUCCESS"`, `"FAILURE"`. |
| `details` | Object | No | Contextual metadata (model name, file name). |
| `created_at` | Date | Yes | Timestamp. |

**Indexes:**
```javascript
db.usage_logs.createIndex({ "org_id": 1, "created_at": -1 });
```

---

## 4. Architectural Evaluation: Object Storage vs. MongoDB GridFS

A critical architectural decision for DocuMind AI is how to store the original uploaded binary files (PDFs, DOCX files).

### Comparison Analysis

| Evaluation Metric | Local Filesystem / Cloud Object Storage (S3 / MinIO) | MongoDB GridFS |
| :--- | :--- | :--- |
| **Database Bloat** | **Zero DB bloat.** Keeps database size focused on searchable JSON metadata and vectors. | **High DB bloat.** Binary chunks inflate database storage and operational backup size. |
| **Memory Impact on Atlas (M0 Free Tier)** | **Zero Atlas impact.** M0 tier has a strict 512MB storage cap; storing PDFs in GridFS would hit the limit after 20-30 uploads. | **Exceeds Free Tier.** 20 x 20MB files = 400MB, exhausting the 512MB free tier rapidly. |
| **Streaming Performance** | Native OS filesystem or direct presigned S3 URLs provide high-speed HTTP range requests. | Chunks are reassembled from `fs.chunks` and buffered in application memory. |
| **Operational Simplicity** | In local dev: stores directly in `backend/storage/uploads/`. In cloud: seamless S3 drop-in. | Self-contained inside MongoDB, no external directory needed. |

### Architectural Decision Record & Open Decision Status
- **Recommended Strategy:** **Local Filesystem for Local Development (`backend/storage/uploads/`), transitioning to Cloud Object Storage (AWS S3 / MinIO / GCS) for Cloud Deployment.**
- **GridFS Evaluation:** GridFS is **rejected** for production and free-tier Atlas because the 512MB M0 storage limit would be prematurely exhausted by raw PDF binaries.
- **Formal Status:** Recorded in `DECISIONS.md` as **ADR 006**.
