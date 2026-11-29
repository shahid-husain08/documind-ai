# Acceptance Criteria — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved for Implementation & Quality Assurance  
**Standard:** Behavior-Driven Development (BDD / Given-When-Then)  

---

## 1. Overview & Verification Standard

This document details the definitive conditions and pass/fail criteria required for every feature module of DocuMind AI. A feature is marked as **COMPLETED** if and only if all corresponding acceptance criteria pass automated tests (unit/integration/E2E) and manual QA verification.

---

## 2. Module 1: Authentication & Multi-Tenancy

### AC-AUTH-01: User Registration
- **Scenario:** Successful new user account creation.
  - **Given:** A user provides a valid, unique email address, a password with at least 8 characters (including at least 1 digit and 1 uppercase letter), and a non-empty name.
  - **When:** The user submits `POST /api/v1/auth/register`.
  - **Then:** 
    - The backend hashes the password using bcrypt with salt rounds >= 12.
    - A new user record is created with `is_active: true`.
    - A default organization (e.g. `"<Name>'s Organization"`) and a default workspace are automatically provisioned.
    - A membership record linking the user to the organization with role `Owner` is created.
    - The API returns `201 Created` with valid access and refresh JWTs.

- **Scenario:** Duplicate email registration rejection.
  - **Given:** An email already exists in the `users` collection.
  - **When:** A registration request is sent with that email.
  - **Then:** The API returns `400 Bad Request` with error code `EMAIL_ALREADY_EXISTS`. No plaintext password is ever written to logs or database.

### AC-AUTH-02: Tenant Data Isolation
- **Scenario:** Tenant cross-access prohibition.
  - **Given:** User A belongs exclusively to Organization 1 (`org_id: org_1`).
  - **When:** User A attempts to read or modify documents, workspaces, or chats belonging to Organization 2 (`org_id: org_2`) using valid auth tokens.
  - **Then:** The backend returns `403 Forbidden` or `404 Not Found`. In no circumstances does the API leak document titles, IDs, or metadata across organizational boundaries.

---

## 3. Module 2: Document Ingestion & Text Processing

### AC-DOC-01: File Format & Size Validation
- **Scenario:** Valid document upload.
  - **Given:** An authenticated user with role `Owner`, `Admin`, or `Member`.
  - **When:** The user uploads a file with extension `.pdf`, `.docx`, or `.txt` whose file size is <= 25.0 MB and whose magic byte signature matches the declared MIME type.
  - **Then:** 
    - The API responds with `202 Accepted` returning a `document_id` and initial status `"PROCESSING"`.
    - The file is saved to storage without filename collisions.

- **Scenario:** Invalid file upload rejection.
  - **Given:** An executable file disguised with a `.pdf` extension or a document exceeding 25.0 MB.
  - **When:** The user submits the file via `POST /api/v1/workspaces/{id}/documents`.
  - **Then:** The API immediately rejects the request with `422 Unprocessable Entity` or `413 Payload Too Large` without persisting the file to disk or database.

### AC-DOC-02: Text Extraction & Chunking Integrity
- **Scenario:** Document text parsing and chunk generation.
  - **Given:** A valid 15-page text PDF document uploaded for ingestion.
  - **When:** The background processing worker processes the document.
  - **Then:**
    - The text extractor extracts textual content page-by-page.
    - The text is split into chunks of approximately 512 tokens with 100 token overlaps.
    - No chunk splits mid-word.
    - Every created chunk in `document_chunks` includes `page_number`, `chunk_index`, `document_id`, `org_id`, and `workspace_id`.
    - Upon completion, the document status updates to `"COMPLETED"`, with populated `page_count` and `chunk_count`.

---

## 4. Module 3: Vector Embeddings & MongoDB Atlas Search

### AC-VEC-01: Embedding Generation
- **Scenario:** Normalized dense vector generation via `multilingual-e5-small`.
  - **Given:** Text passages extracted from document chunks.
  - **When:** The embedding service generates embeddings.
  - **Then:**
    - Every passage chunk is prefixed with `"passage: "`.
    - Every user query is prefixed with `"query: "`.
    - Generated vector arrays contain exactly **384 float32 dimensions**.
    - Vectors are L2-normalized (length equals 1.0 within float precision).
    - Embedding generation for 50 chunks executes in under 5.0 seconds on an 8GB CPU machine.

### AC-VEC-02: Scoped Vector Search Accuracy
- **Scenario:** Vector similarity search with tenant scoping.
  - **Given:** 1,000 indexed chunks across Organization 1 and Organization 2 in MongoDB Atlas.
  - **When:** An authorized query is sent for Organization 1.
  - **Then:**
    - Atlas `$vectorSearch` returns the top-K chunks sorted by cosine similarity score.
    - All returned chunks strictly have `org_id == "org_1"`.
    - Chunks from Organization 2 are strictly filtered out before retrieval.
    - Query retrieval execution completes within 350ms (P95).

---

## 5. Module 4: RAG Pipeline & Ollama Qwen2.5 3B Inference

### AC-RAG-01: Grounded Response Generation
- **Scenario:** Direct answer grounded in source documents.
  - **Given:** An ingested document stating: *"The company's EBITDA margin for 2024 was 28.4%."*
  - **When:** The user asks: *"What was the EBITDA margin for 2024?"*
  - **Then:**
    - The retrieved context contains the relevant chunk.
    - `Qwen2.5 3B` generates a response stating 28.4%.
    - The response contains an inline citation marker pointing to the exact document and page.

### AC-RAG-02: Hallucination Refusal Fallback
- **Scenario:** Out-of-context query.
  - **Given:** Uploaded documents contain only internal IT procedures.
  - **When:** The user asks: *"What is the recipe for chocolate chip cookies?"*
  - **Then:**
    - The model refuses to fabricate an answer.
    - The response states that the uploaded documents do not contain information to answer the question.
    - No false citations are produced.

### AC-RAG-03: Real-Time Token Streaming
- **Scenario:** Streaming response delivery.
  - **Given:** An active chat conversation.
  - **When:** The user submits a prompt with `stream: true`.
  - **Then:**
    - The backend establishes a Server-Sent Events (SSE) stream.
    - The first token delta is delivered to the client within 2.0 seconds on CPU.
    - Tokens stream continuously without buffering the entire output in memory.

---

## 6. Module 5: Citations & Evidence Verification

### AC-CITE-01: Citation Payload Structure & Verification
- **Scenario:** Citation click-through in the UI.
  - **Given:** An assistant response containing citation `[Doc: 1, Page: 4]`.
  - **When:** The user clicks the citation badge.
  - **Then:**
    - The UI opens a slide-over Document Drawer.
    - The document is navigated to Page 4.
    - The exact chunk text used as context is visually highlighted with a distinct background color.

---

## 7. Module 6: Role-Based Access Control (RBAC)

### AC-RBAC-01: Permission Matrix Enforcement

| Role | Upload Docs | Delete Docs | Query Chat | Invite Members | Change Org Settings |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Owner** | Yes | Yes | Yes | Yes | Yes |
| **Admin** | Yes | Yes | Yes | Yes | No |
| **Member** | Yes | Only Own | Yes | No | No |
| **Viewer** | No | No | Yes (Read Only) | No | No |

- **Scenario:** Viewer attempting document upload.
  - **Given:** A user with role `Viewer` in workspace `ws_1`.
  - **When:** The user sends `POST /api/v1/workspaces/ws_1/documents`.
  - **Then:** The backend rejects the request with `403 Forbidden` (`"Insufficient permissions"`).

---

## 8. Module 7: Hardware & Memory Budget Constraints

### AC-HW-01: 8GB RAM Budget Compliance
- **Scenario:** Concurrent local execution of backend, frontend, embedding pipeline, and Ollama.
  - **Given:** Developer machine with 8GB total physical RAM and Intel integrated graphics.
  - **When:** The full DocuMind AI stack is running (FastAPI + Vite React + Ollama Qwen2.5 3B Q4_K_M + local e5 embedder) and a 20-page document is processed while generating a RAG response.
  - **Then:**
    - Total resident memory usage for all DocuMind AI processes does not exceed **4.0 GB**.
    - No Out-Of-Memory (OOM) process crashes occur.
    - CPU utilization does not cause system lockups or freeze the OS UI.
