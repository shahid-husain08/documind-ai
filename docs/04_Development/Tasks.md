# Phase-Wise Implementation Roadmap & Task Backlog — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved for Implementation Tracking  
**Rule:** No task shall be marked `COMPLETED` without verified implementation and automated test evidence.  

---

## Task Status Legend
- `PENDING`: Not yet started.
- `IN_PROGRESS`: Actively being implemented.
- `BLOCKED`: Awaiting dependency resolution.
- `COMPLETED`: Implemented, verified, and passing all acceptance tests.

---

## Phase 0: Project Foundation & Environment Verification

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-001** | Initialize Git repository & root configuration files (`.gitignore`, `.env.example`, `README.md`) | None | P0 | COMPLETED | Git repo initialized; sensitive files ignored. | `README.md`, `.gitignore` |
| **TASK-002** | Create backend `requirements.txt` with pinned dependencies (`pymongo>=4.9.0,<5.0.0`, `fastapi`, `fastembed`, etc.) | None | P0 | COMPLETED | Clean install in virtual environment without conflicts. | `DEVELOPMENT_SETUP.md`, `Tech_stack.md` |
| **TASK-003** | Verify Ollama daemon and local `qwen2.5:3b` model pull | None | P0 | COMPLETED | `ollama run qwen2.5:3b` generates output on CPU. | `DEVELOPMENT_SETUP.md` |
| **TASK-004** | Set up MongoDB Atlas M0 cluster & configure connection string | None | P0 | COMPLETED | Successful async connection ping via PyMongo Async API (`AsyncMongoClient`). | `DEVELOPMENT_SETUP.md`, `database_schema.md` |

---

## Phase 1: Authentication, Multi-Tenancy & RBAC

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-101** | Implement MongoDB connection lifecycle via `AsyncMongoClient` in `backend/app/database/mongodb.py` | TASK-004 | P0 | COMPLETED | FastAPI startup and shutdown hooks connect/disconnect cleanly without synchronous blocking. | `database_schema.md`, `Architecture.md` |
| **TASK-102** | Implement Pydantic domain models for User, Org, Workspace, Membership | TASK-002 | P0 | COMPLETED | Schema validation passes all BSON type invariants; 13 unit tests pass. | `database_schema.md` |
| **TASK-103** | Implement security utilities: bcrypt password hashing & JWT token generation/decoding | TASK-002 | P0 | PENDING | `AC-AUTH-01`: bcrypt >= 12 rounds, JWT HS256 expiry. | `SECURITY.md` |
| **TASK-104** | Build User Registration & Login endpoints (`/api/v1/auth/*`) | TASK-102, TASK-103 | P0 | PENDING | `AC-AUTH-01`: Auto-creates default Org & Workspace with Owner role. | `API_documentation.md` |
| **TASK-105** | Implement Auth & Tenant Isolation Dependency Injection (`get_current_tenant`) | TASK-104 | P0 | PENDING | `AC-AUTH-02`: Rejects cross-tenant access with 403. | `SECURITY.md`, `Architecture.md` |
| **TASK-106** | Implement RBAC Permission Decorator / Dependency (`require_role`) | TASK-105 | P0 | PENDING | `AC-RBAC-01`: Viewer cannot upload; Admin cannot change org billing. | `SECURITY.md`, `Acceptance_criteria.md` |

---

## Phase 2: Document Ingestion & Text Processing

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-201** | Build Document Upload endpoint (`/workspaces/{id}/documents`) with file validation | TASK-105 | P0 | PENDING | `AC-DOC-01`: Magic bytes verification, 25MB cap, UUID storage. | `API_documentation.md`, `SECURITY.md` |
| **TASK-202** | Implement Document Parsers (`pypdf`, `pdfplumber`, `python-docx`, `txt`) | TASK-201 | P0 | PENDING | `AC-DOC-02`: Accurate text extraction with page marker preservation. | `RAG_PIPELINE.md` |
| **TASK-203** | Implement Text Normalizer & Cleaning Service | TASK-202 | P0 | PENDING | Control characters stripped; clean paragraphs preserved. | `RAG_PIPELINE.md` |
| **TASK-204** | Implement Recursive Character Chunker with Header Injection | TASK-203 | P0 | PENDING | `AC-DOC-02`: ~512 token chunks, 100 token overlap, parent tags. | `RAG_PIPELINE.md`, `DECISIONS.md` |
| **TASK-205** | Implement Async Background Ingestion Worker & Polling Status Endpoint | TASK-204 | P0 | PENDING | Ingestion runs non-blocking; status updates to `COMPLETED`. | `Architecture.md`, `user_flows.md` |

---

## Phase 3: Local Vector Embeddings & Atlas Vector Search

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-301** | Implement Embedding Service via `fastembed` with `multilingual-e5-small` (and native fallback `paraphrase-multilingual-MiniLM-L12-v2`) | TASK-002 | P0 | PENDING | `AC-VEC-01`: 384-dim normalized vectors; `"passage: "` & `"query: "` prefixes for e5. | `MODEL_CARDS_AND_LICENSES.md` |
| **TASK-302** | Build Atlas Vector Index (`vector_index_chunks`) & Mongo aggregation helper | TASK-301, TASK-004 | P0 | PENDING | Index active in Atlas with cosine metric and filter paths. | `database_schema.md` |
| **TASK-303** | Implement Scoped Vector Retrieval Service with metadata pre-filtering | TASK-302 | P0 | PENDING | `AC-VEC-02`: Pre-filters on `org_id` and `workspace_id`; latency < 350ms. | `Architecture.md`, `RAG_PIPELINE.md` |

---

## Phase 4: Local LLM Orchestration & RAG Pipeline

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-401** | Implement Async Ollama HTTP Client (`httpx.AsyncClient`) | TASK-003 | P0 | PENDING | Streams tokens from `http://localhost:11434/api/generate`. | `Architecture.md` |
| **TASK-402** | Implement RAG Context Assembler & System Prompt Guardrails | TASK-303, TASK-401 | P0 | PENDING | `AC-RAG-01`: XML delimiters; strict anti-hallucination instruction. | `RAG_PIPELINE.md`, `SECURITY.md` |
| **TASK-403** | Implement Deterministic Citation Parser & Cross-Validator | TASK-402 | P0 | PENDING | `AC-CITE-01`: Parses `[Doc: X, Page: Y]` and validates against context. | `RAG_PIPELINE.md`, `Acceptance_criteria.md` |
| **TASK-404** | Build Conversational SSE Chat Endpoint (`/workspaces/{id}/chat/...`) | TASK-403 | P0 | PENDING | `AC-RAG-03`: Streams SSE token events, followed by citation payload. | `API_documentation.md` |
| **TASK-405** | Implement Single-Document Summarization Service (`/documents/{id}/summarize`)| TASK-401, TASK-204 | P1 | PENDING | Produces structured bullet summary; caches in document record. | `PRD.md`, `API_documentation.md` |

---

## Phase 5: Frontend UI & Interactive Client

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-501** | Scaffold Vite React TypeScript project with Tailwind CSS & Lucide Icons | TASK-001 | P0 | PENDING | Clean dev server launch on port 5173. | `DEVELOPMENT_SETUP.md`, `Design.md` |
| **TASK-502** | Build Authentication Pages (Sign Up, Sign In) & Token Store | TASK-104, TASK-501 | P0 | PENDING | Login saves JWT; redirects to Workspace Dashboard. | `user_flows.md`, `Design.md` |
| **TASK-503** | Build Workspace Navigation & Document Library Sidebar | TASK-502 | P0 | PENDING | Lists workspaces, active documents, and conversation threads. | `Design.md` |
| **TASK-504** | Build Document Upload Modal with Drag-and-Drop & Progress Polling | TASK-201, TASK-503 | P0 | PENDING | Real-time upload progress; triggers status polling. | `Design.md`, `Acceptance_criteria.md` |
| **TASK-505** | Build Conversational RAG Chat Interface with SSE Live Streaming | TASK-404, TASK-503 | P0 | PENDING | Live token streaming with animated cursor; markdown rendering. | `Design.md`, `user_flows.md` |
| **TASK-506** | Build Interactive Citation Badge & Slide-Over Document Drawer | TASK-403, TASK-505 | P0 | PENDING | `AC-CITE-01`: Clicking citation pill opens drawer at exact page excerpt. | `Design.md`, `Acceptance_criteria.md` |

---

## Phase 6: Testing, Quality Assurance & Security Audit

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-601** | Build Unit Test Suite for Parsers, Chunker, and JWT Security | TASK-204, TASK-103 | P0 | PENDING | >= 80% test coverage across core utility modules. | `TESTING_STRATEGY.md` |
| **TASK-602** | Build Integration Test Suite for Auth, Ingestion, and RBAC | TASK-106, TASK-205 | P0 | PENDING | Automated test suite passes; asserts cross-tenant isolation. | `TESTING_STRATEGY.md` |
| **TASK-603** | Build Automated AI Evaluation Benchmark Suite (`run_ai_eval.py`) | TASK-404 | P1 | PENDING | HitRate@5 >= 85%, Faithfulness == 100% on golden dataset. | `AI_EVALUATION.md` |
| **TASK-604** | Verify 8GB RAM Hardware Budget Compliance on Local Dev Machine | All Phase 1-5 | P0 | PENDING | `AC-HW-01`: Peak resident RAM <= 4.0 GB across all DocuMind AI processes. | `Tech_stack.md`, `Acceptance_criteria.md` |

---

## Phase 7: Phase 2 Fast Follow & Enhancements

| Task ID | Task Description | Dependencies | Priority | Status | Acceptance Criteria Reference | Relevant Docs |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **TASK-701** | Integrate Tesseract OCR for scanned image PDFs | Phase 2 | P1 | PENDING | Extracts text from scanned PDFs with < 50 characters. | `PRD.md`, `RAG_PIPELINE.md` |
| **TASK-702** | Implement Cross-Document Semantic Comparison Flow | Phase 4 | P2 | PENDING | Generates side-by-side clause diff markdown table. | `PRD.md`, `user_flows.md` |
| **TASK-703** | Integrate `bge-reranker-base` Neural Cross-Encoder | Phase 3 | P2 | PENDING | Top 20 chunks reranked to top 5. | `MODEL_CARDS_AND_LICENSES.md` |
| **TASK-704** | Migrate BackgroundTasks to Celery + Redis for Distributed Scaling | Phase 2 | P2 | PENDING | Worker processes decoupled from web API server. | `Architecture.md`, `DEPLOYMENT.md` |
