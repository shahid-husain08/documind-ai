# User Flows & System Workflows — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved for Implementation  
**Audience:** Product Managers, Frontend Engineers, Backend Architects, QA Engineers  

---

## 1. Overview

This document specifies the primary user journeys and data transitions across DocuMind AI. Each user journey captures preconditions, step-by-step interactions, backend state changes, error handling paths, and postconditions.

---

## 2. Core User Flows

```mermaid
flowchart TD
    Start([User Arrives]) --> Auth{Authenticated?}
    Auth -- No --> SignUp[Sign Up / Login]
    SignUp --> OrgCheck{Belongs to Org?}
    OrgCheck -- No --> CreateOrg[Create Organization & Default Workspace]
    OrgCheck -- Yes --> Dashboard[Access Workspace Dashboard]
    Auth -- Yes --> Dashboard

    Dashboard --> Action{User Intent}
    Action --> Upload[Upload Document]
    Action --> Search[Search Documents / Filter]
    Action --> Chat[Start / Resume RAG Chat]
    Action --> Summarize[Generate Document Summary]
    Action --> Admin[Manage Team / Settings]

    Upload --> IngestionPipe[Background Ingestion Pipeline]
    IngestionPipe --> DocReady[Document Indexed & Ready]
    DocReady --> Chat

    Chat --> CitationFlow[Inspect Verifiable Citations]
    Search --> CitationFlow
```

---

## 3. Detailed Journey Workflows

### 3.1 Flow 1: User Onboarding, Authentication & Organization Setup

#### 3.1.1 Description
A new user registers, sets up an organization, creates a default workspace, and receives JWT tokens for session management.

#### 3.1.2 Preconditions
- User has an internet connection and a valid email address.
- Backend API and MongoDB Atlas connection are operational.

#### 3.1.3 Workflow Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User as User / Browser
    participant FE as Frontend (React + Vite)
    participant API as Backend (FastAPI)
    participant DB as MongoDB Atlas

    User->>FE: Enters email, password, full name
    FE->>API: POST /api/v1/auth/register
    API->>DB: Check if email exists
    alt Email already registered
        DB-->>API: User found
        API-->>FE: 400 Bad Request ("Email already in use")
        FE-->>User: Display error notification
    else Email available
        API->>API: Hash password with bcrypt
        API->>DB: Insert new user document
        API->>DB: Create default Organization & Workspace
        API->>DB: Create Membership (Role: Owner)
        API->>API: Generate Access JWT & Refresh Token
        API-->>FE: 201 Created {tokens, user, default_workspace}
        FE->>FE: Store tokens securely (memory / HttpOnly cookie)
        FE-->>User: Redirect to Workspace Dashboard
    end
```

#### 3.1.4 Error Branches
- Invalid password complexity (minimum 8 characters, numbers/symbols).
- Malformed email syntax.
- Transient database connection failure (returns `503 Service Unavailable`).

---

### 3.2 Flow 2: Document Upload, Validation & Async Ingestion Pipeline

#### 3.2.1 Description
A workspace member uploads a business document (PDF, DOCX, TXT). The backend validates file integrity, stores metadata, and triggers an asynchronous processing pipeline that performs text extraction, chunking, embedding generation, and vector indexing.

#### 3.2.2 Workflow Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User as Knowledge Worker
    participant FE as Frontend Dashboard
    participant API as FastAPI Ingestion Router
    participant Worker as Background Pipeline
    participant Extractor as Text Extractor (pypdf/docx)
    participant Embedder as e5 Embedding Service
    participant DB as MongoDB Atlas (Chunks + Vector Index)

    User->>FE: Drag & drop document (e.g., Annual_Report.pdf)
    FE->>API: POST /api/v1/workspaces/{id}/documents (multipart/form-data)
    API->>API: Validate file extension, magic bytes, size (<= 25MB)
    alt Validation Fails
        API-->>FE: 422 Unprocessable Entity ("Invalid file type or size exceeded")
        FE-->>User: Show upload rejection toast
    else Validation Passes
        API->>DB: Create Document Record (status: "PROCESSING")
        API->>API: Save raw file to storage (local / GridFS)
        API->>Worker: Enqueue Background Ingestion Task
        API-->>FE: 202 Accepted {document_id, status: "PROCESSING"}
        FE-->>User: Show processing progress indicator in UI

        par Background Async Processing
            Worker->>Extractor: Extract text & page boundaries
            alt Scanned document (no text found)
                Worker->>Worker: Fallback to OCR (Phase 2)
            end
            Worker->>Worker: Clean & normalize text
            Worker->>Worker: Split into chunks (512 tokens, 100 overlap)
            Worker->>Embedder: Generate dense embeddings for chunks
            Embedder-->>Worker: Return 384-dim vector arrays
            Worker->>DB: Bulk insert chunks into `document_chunks`
            Worker->>DB: Update Document (status: "COMPLETED", chunk_count, page_count)
        end

        FE->>API: Poll GET /api/v1/documents/{id}/status
        API-->>FE: Status: "COMPLETED"
        FE-->>User: Update status pill to "Ready for Chat"
    end
```

---

### 3.3 Flow 3: Conversational RAG Query & Citation Verification

#### 3.3.1 Description
The user asks a specific question about an ingested document or across all documents in the workspace. The system retrieves relevant chunks via vector search, constructs an augmented prompt, streams the answer from `Qwen2.5 3B` via Ollama, and injects clickable citations.

#### 3.3.2 Workflow Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User as Knowledge Worker
    participant FE as Chat Interface
    participant API as FastAPI Chat/RAG Router
    participant Embedder as e5 Embedding Service
    participant DB as MongoDB Atlas ($vectorSearch)
    participant Ollama as Ollama Service (Qwen2.5 3B)

    User->>FE: Types "What was the Q3 revenue growth and margins?"
    FE->>API: POST /api/v1/chat/conversations/{id}/messages (streaming: true)
    API->>DB: Save User Message in `messages` collection
    API->>Embedder: Generate query embedding ("query: What was...")
    Embedder-->>API: 384-dimensional query vector
    API->>DB: Execute $vectorSearch with org_id & workspace_id filter
    DB-->>API: Top-K (e.g. 5) most relevant document chunks
    API->>API: Construct system prompt with strict context & citation tags
    API->>Ollama: POST /api/generate (Prompt + Context chunks, stream: true)
    
    loop Stream Output Tokens
        Ollama-->>API: Yield token delta
        API-->>FE: Server-Sent Events (SSE) token chunks
        FE-->>User: Render live text in chat bubble
    end

    API->>API: Extract citation references ([Doc: 1, Page: 4])
    API->>DB: Save Assistant Message with citation metadata
    API-->>FE: Final SSE event with complete citation payloads
    
    User->>FE: Clicks citation tag [Doc: 1, Page: 4]
    FE-->>User: Opens Document Drawer highlighting exact source chunk
```

---

### 3.4 Flow 4: Single-Document Summarization

#### 3.4.1 Description
The user requests an executive summary of an uploaded document.

#### 3.4.2 Steps
1. User clicks "Summarize Document" on the document details page.
2. Frontend sends `POST /api/v1/documents/{id}/summarize` with optional parameter `format: "bullet_points" | "executive"`.
3. Backend checks if a cached summary already exists in the `documents` collection:
   - If **yes**, immediately returns the cached summary.
   - If **no**, selects the introductory and concluding chunks or synthesizes hierarchical chunk summaries using `Qwen2.5 3B`.
4. The generated summary is persisted to the document record.
5. The summary is displayed in the Document Overview pane.

---

### 3.5 Flow 5: Workspace Member Management & RBAC Permissions

#### 3.5.1 Description
An Organization Admin invites new members and manages workspace roles.

#### 3.5.2 Workflow Matrix
```mermaid
flowchart TD
    Admin[Org Admin / Owner] --> Invite[Invite User via Email & Assign Role]
    Invite --> RoleChoice{Assign Role}
    RoleChoice --> AdminRole[Admin: Full Workspace & Member Control]
    RoleChoice --> MemberRole[Member: Upload Docs, Chat, Create Sessions]
    RoleChoice --> ViewerRole[Viewer: Read Documents & Query Chat Only]
    
    AdminRole --> PermStore[Update `memberships` Collection]
    MemberRole --> PermStore
    ViewerRole --> PermStore
```

---

### 3.6 Flow 6: Document Comparison (Phase 2)

#### 3.6.1 Description
A user selects two documents (e.g., Contract_v1.pdf vs. Contract_v2.pdf) to perform a comparative diff and clause-by-clause analysis.

#### 3.6.2 Steps
1. User navigates to "Document Comparison" tab.
2. User selects Source Document A and Target Document B.
3. User enters prompt: *"Highlight changes in liability, indemnity, and termination clauses."*
4. Backend retrieves corresponding chunks for both documents matching the semantic topic.
5. `Qwen2.5 3B` synthesizes a structured markdown table comparing differences, risk changes, and clause modifications.
6. Frontend renders a side-by-side comparative diff with synchronized citation links.
