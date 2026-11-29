# API Documentation & Endpoint Specification — DocuMind AI

**Document Version:** 1.0.0  
**Base URL:** `http://localhost:8000/api/v1` (Production: `https://api.documind.ai/api/v1`)  
**Specification Standard:** RESTful OpenAPI 3.1 & Server-Sent Events (SSE)  
**Security Scheme:** HTTP Bearer JWT (`Authorization: Bearer <token>`)  

---

## 1. Global Standards & Conventions

### 1.1 Headers
- **Client Requests:**
  - `Authorization: Bearer <jwt_access_token>` (Mandatory on all protected endpoints)
  - `Content-Type: application/json` (or `multipart/form-data` for file uploads)
  - `X-Workspace-ID: <workspace_id>` (Optional override for workspace scoping)
- **Server Responses:**
  - `Content-Type: application/json` (or `text/event-stream` for chat generation)

### 1.2 Standard Error Response Model
All 4xx and 5xx errors return a consistent JSON envelope:
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested document does not exist or you do not have permission to view it.",
    "details": { "document_id": "67497d52a2b0c3d4e5f67890" },
    "request_id": "req_88f91c94ba02"
  }
}
```

---

## 2. Authentication Endpoints (`/auth`)

### 2.1 Register New User & Tenant
- **Endpoint:** `POST /auth/register`
- **Auth Required:** No
- **Request Body:**
```json
{
  "email": "sarah.chen@acme.com",
  "password": "StrongPassword123!",
  "full_name": "Sarah Chen",
  "organization_name": "Acme Innovations"
}
```
- **Response `201 Created`:**
```json
{
  "user": {
    "id": "67497d52a2b0c3d4e5f67890",
    "email": "sarah.chen@acme.com",
    "full_name": "Sarah Chen",
    "is_active": true
  },
  "organization": {
    "id": "67497d52a2b0c3d4e5f67891",
    "name": "Acme Innovations",
    "slug": "acme-innovations"
  },
  "default_workspace": {
    "id": "67497d52a2b0c3d4e5f67892",
    "name": "Default Workspace"
  },
  "tokens": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
    "token_type": "bearer",
    "expires_in": 3600
  }
}
```

### 2.2 User Login
- **Endpoint:** `POST /auth/login`
- **Auth Required:** No
- **Request Body:**
```json
{
  "email": "sarah.chen@acme.com",
  "password": "StrongPassword123!"
}
```
- **Response `200 OK`:** Returns same `tokens` and user profile payload as registration.

### 2.3 Refresh Token
- **Endpoint:** `POST /auth/refresh`
- **Auth Required:** No (Refresh Token in body or header)
- **Request Body:** `{ "refresh_token": "eyJhbGciOi..." }`
- **Response `200 OK`:** Returns new `access_token` and updated expiration.

### 2.4 Get Current User Profile
- **Endpoint:** `GET /auth/me`
- **Auth Required:** Yes
- **Response `200 OK`:** Returns user details, organizations, memberships, and role assignments.

---

## 3. Organization & Workspace Management

### 3.1 List User Workspaces
- **Endpoint:** `GET /orgs/{org_id}/workspaces`
- **Auth Required:** Yes (Member of `org_id`)
- **Response `200 OK`:**
```json
[
  {
    "id": "67497d52a2b0c3d4e5f67892",
    "org_id": "67497d52a2b0c3d4e5f67891",
    "name": "Legal & Compliance",
    "description": "Contracts and regulatory guidelines",
    "document_count": 14,
    "created_at": "2026-11-29T10:00:00Z"
  }
]
```

### 3.2 Create Workspace
- **Endpoint:** `POST /orgs/{org_id}/workspaces`
- **Auth Required:** Yes (Role: `Owner` or `Admin`)
- **Request Body:**
```json
{
  "name": "Financial Audits",
  "description": "Internal and external audit documentation"
}
```
- **Response `201 Created`:** Returns created workspace record.

---

## 4. Document Ingestion & Management (`/workspaces/{workspace_id}/documents`)

### 4.1 Upload Document
- **Endpoint:** `POST /workspaces/{workspace_id}/documents`
- **Auth Required:** Yes (Role: `Owner`, `Admin`, or `Member`)
- **Content-Type:** `multipart/form-data`
- **Form Data:**
  - `file`: Binary file content (`.pdf`, `.docx`, `.txt`)
  - `title`: Optional custom display title (defaults to filename)
  - `tags`: Optional JSON string array (e.g. `["finance", "q3"]`)
- **Response `202 Accepted`:**
```json
{
  "id": "674980a1b2c3d4e5f6789012",
  "workspace_id": "67497d52a2b0c3d4e5f67892",
  "title": "Annual_Report_2024.pdf",
  "status": "PROCESSING",
  "file_type": "pdf",
  "file_size_bytes": 4829104,
  "message": "Document accepted for processing. Ingestion pipeline started in background."
}
```

### 4.2 Poll Ingestion Status
- **Endpoint:** `GET /workspaces/{workspace_id}/documents/{document_id}/status`
- **Auth Required:** Yes
- **Response `200 OK`:**
```json
{
  "id": "674980a1b2c3d4e5f6789012",
  "status": "COMPLETED",
  "progress_percentage": 100,
  "page_count": 28,
  "chunk_count": 74,
  "error": null,
  "updated_at": "2026-11-29T10:04:12Z"
}
```

### 4.3 List Documents in Workspace
- **Endpoint:** `GET /workspaces/{workspace_id}/documents`
- **Auth Required:** Yes
- **Query Parameters:**
  - `page`: default `1`
  - `limit`: default `20` (max 100)
  - `status`: optional filter (`COMPLETED`, `PROCESSING`, `FAILED`)
  - `search`: optional substring search on title
- **Response `200 OK`:**
```json
{
  "items": [
    {
      "id": "674980a1b2c3d4e5f6789012",
      "title": "Annual_Report_2024.pdf",
      "file_type": "pdf",
      "file_size_bytes": 4829104,
      "status": "COMPLETED",
      "page_count": 28,
      "chunk_count": 74,
      "created_at": "2026-11-29T10:03:55Z"
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20,
  "total_pages": 1
}
```

### 4.4 Delete Document
- **Endpoint:** `DELETE /workspaces/{workspace_id}/documents/{document_id}`
- **Auth Required:** Yes (Role: `Owner`, `Admin`, or uploader)
- **Response `200 OK`:** `{ "success": true, "deleted_chunks": 74 }`

### 4.5 Generate Document Summary
- **Endpoint:** `POST /workspaces/{workspace_id}/documents/{document_id}/summarize`
- **Auth Required:** Yes
- **Request Body:**
```json
{
  "format": "bullet_points"
}
```
- **Response `200 OK`:**
```json
{
  "document_id": "674980a1b2c3d4e5f6789012",
  "format": "bullet_points",
  "summary": "- Revenue increased by 14.2% YoY.\n- Operating margins expanded to 21.8%.\n- Cloud infrastructure migration reached 92% completion.",
  "cached": false,
  "generated_at": "2026-11-29T10:05:00Z"
}
```

---

## 5. Conversational RAG & Chat Endpoints (`/workspaces/{workspace_id}/chat`)

### 5.1 Create Conversation Session
- **Endpoint:** `POST /workspaces/{workspace_id}/chat/conversations`
- **Auth Required:** Yes
- **Request Body:**
```json
{
  "title": "Annual Report Inquiries",
  "document_id": "674980a1b2c3d4e5f6789012"
}
```
- **Response `201 Created`:**
```json
{
  "id": "67498112a2b0c3d4e5f67899",
  "workspace_id": "67497d52a2b0c3d4e5f67892",
  "title": "Annual Report Inquiries",
  "document_id": "674980a1b2c3d4e5f6789012",
  "created_at": "2026-11-29T10:06:00Z"
}
```

### 5.2 List Messages in Conversation
- **Endpoint:** `GET /workspaces/{workspace_id}/chat/conversations/{conversation_id}/messages`
- **Auth Required:** Yes
- **Response `200 OK`:** List of user and assistant messages with citations.

### 5.3 Send Message & Stream RAG Response (SSE)
- **Endpoint:** `POST /workspaces/{workspace_id}/chat/conversations/{conversation_id}/messages`
- **Auth Required:** Yes
- **Request Body:**
```json
{
  "content": "What was the total operating cash flow reported for 2024?",
  "stream": true
}
```
- **Response `200 OK` (Stream: `text/event-stream`):**
```
event: token
data: {"token": "The "}

event: token
data: {"token": "total "}

event: token
data: {"token": "operating "}

event: token
data: {"token": "cash flow for 2024 was $412 million [Doc: 1, Page: 18]."}

event: citation
data: {
  "citations": [
    {
      "citation_id": 1,
      "document_id": "674980a1b2c3d4e5f6789012",
      "document_title": "Annual_Report_2024.pdf",
      "page_number": 18,
      "chunk_id": "674980a2b2c3d4e5f6789055",
      "snippet": "Net cash generated from operating activities totaled $412.3 million for the fiscal year ended December 31, 2024..."
    }
  ]
}

event: done
data: {"message_id": "67498144a2b0c3d4e5f678aa", "total_tokens": 128, "latency_ms": 1420}
```

---

## 6. Semantic Vector Search Endpoint (`/workspaces/{workspace_id}/search`)

### 6.1 Direct Semantic Retrieval
- **Endpoint:** `POST /workspaces/{workspace_id}/search`
- **Auth Required:** Yes
- **Request Body:**
```json
{
  "query": "indemnity liability clause limit",
  "limit": 5,
  "document_id": null,
  "filters": {
    "tags": ["legal"]
  }
}
```
- **Response `200 OK`:**
```json
{
  "results": [
    {
      "chunk_id": "674980a2b2c3d4e5f6789060",
      "document_id": "674980a1b2c3d4e5f6789012",
      "document_title": "Master_Services_Agreement.pdf",
      "page_number": 12,
      "score": 0.8841,
      "content": "Neither party shall be liable for aggregate damages exceeding two times the total fees paid under this agreement..."
    }
  ]
}
```

---

## 7. System Health & Telemetry

### 7.1 Liveness & Readiness Probes
- **Endpoint:** `GET /health`
- **Auth Required:** No
- **Response `200 OK`:**
```json
{
  "status": "HEALTHY",
  "services": {
    "database": "CONNECTED",
    "ollama": "CONNECTED",
    "embedding_engine": "READY"
  },
  "ollama_model": "qwen2.5:3b",
  "version": "1.0.0"
}
```
