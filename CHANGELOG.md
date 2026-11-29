# Changelog

All notable changes to DocuMind AI will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.4.0] - 2026-11-29

### Added
- **TASK-102 (Pydantic Domain Models for User, Organization, Workspace, and Membership):**
  - Implemented core BSON and ObjectId handling in [backend/app/models/common.py](file:///d:/project/DocuMind-AI/backend/app/models/common.py):
    - `PyObjectId` via custom `_ObjectIdPydanticAnnotation` implementing `__get_pydantic_core_schema__` and `__get_pydantic_json_schema__`, enabling transparent validation of BSON `ObjectId` and 24-char hex strings across all models without requiring `arbitrary_types_allowed=True` on request models.
    - `MongoBaseModel` with `populate_by_name=True` bridging MongoDB `_id` and Python `id`.
    - `TimestampMixin` providing UTC `created_at` and `updated_at`.
    - `slugify()` utility for deterministic URL-safe organization slug generation.
  - Implemented User domain models in [backend/app/models/user.py](file:///d:/project/DocuMind-AI/backend/app/models/user.py):
    - `UserBase` with strict `email` normalization (lowercase, stripped) and `full_name` whitespace trimming.
    - `UserCreate` with password complexity enforcement (>=8 characters, uppercase, lowercase, numeric digit).
    - `UserLogin` for authentication payloads.
    - `UserInDB` for MongoDB `users` collection containing `hashed_password` (never plaintext).
    - `UserResponse` public projection strictly omitting all password fields.
  - Implemented Organization domain models in [backend/app/models/organization.py](file:///d:/project/DocuMind-AI/backend/app/models/organization.py):
    - `OrgSettings` supporting default quotas (`max_file_size_mb=25`, allowed MIME types).
    - `OrganizationCreate` with automatic deterministic slug generation if omitted.
    - `OrganizationInDB` and `OrganizationResponse`.
  - Implemented Workspace domain models in [backend/app/models/workspace.py](file:///d:/project/DocuMind-AI/backend/app/models/workspace.py):
    - `WorkspaceCreate` requiring valid `org_id` and non-empty `name`.
    - `WorkspaceUpdate` validating non-empty payload and preserving partial update semantics using `model_fields_set` via `to_update_dict()`.
    - `WorkspaceInDB` and `WorkspaceResponse`.
  - Implemented Membership domain models in [backend/app/models/membership.py](file:///d:/project/DocuMind-AI/backend/app/models/membership.py):
    - `UserRole` enum (`"Owner"`, `"Admin"`, `"Member"`, `"Viewer"`).
    - `MembershipCreate`, `MembershipUpdate`, `MembershipInDB`, and `MembershipResponse`.
  - Created comprehensive unit test suite in [backend/tests/unit/test_domain_models.py](file:///d:/project/DocuMind-AI/backend/tests/unit/test_domain_models.py) verifying BSON validation, password complexity, slugification, partial updates, and response field security (13 tests passing).
  - Pinned `email-validator==2.4.0` in [backend/requirements.txt](file:///d:/project/DocuMind-AI/backend/requirements.txt).
  - Corrected `.gitignore` to prevent global `models/` pattern from hiding `backend/app/models/`.

---

## [0.3.0] - 2026-11-29

### Added
- **TASK-101 (FastAPI Application Foundation & Asynchronous Lifespan):**
  - Created central FastAPI application factory and entry point [backend/app/main.py](file:///d:/project/DocuMind-AI/backend/app/main.py) with `@asynccontextmanager` lifespan management.
  - Reconciled MongoDB lifecycle hooks: connects `AsyncMongoClient` during startup and cleanly closes the connection pool during shutdown without unawaited coroutines or socket leaks.
  - Implemented decoupled liveness and readiness monitoring:
    - `GET /health`: In-memory liveness probe responding in < 10ms with zero external I/O.
    - `GET /ready`: Bounded asynchronous readiness probe checking MongoDB Atlas (`mongodb.ping()`), Ollama (`httpx.AsyncClient` with 2.0s timeout), and embedding configuration without loading ONNX weights into RAM during requests.
    - `GET /api/v1/system/health`: Backward-compatible API documentation alias returning detailed structured telemetry.
  - Implemented standard exception handlers for `StarletteHTTPException` and generic unhandled exceptions to guarantee consistent JSON error envelopes and prevent credential or stack trace leakage.
  - Created automated ASGI test suite [backend/tests/integration/test_app_lifespan.py](file:///d:/project/DocuMind-AI/backend/tests/integration/test_app_lifespan.py) with genuine async lifespan management and air-gapped mocks (7 passed).

---

## [0.2.1] - 2026-11-29

### Added
- **TASK-003 (Ollama & Model Verification):**
  - Verified local Ollama daemon (version `0.40.19`) running at `http://localhost:11434`.
  - Confirmed `qwen2.5:3b` (Q4_K_M quantization, 1.93 GB) available without re-downloading.
  - Benchmarked CPU generation performance: Cold load latency 32.7s; warm generation duration 12.37s at ~5.0 tokens/sec.
  - Documented `OLLAMA_BASE_URL`, `OLLAMA_HOST`, `OLLAMA_MODEL`, and `OLLAMA_NUM_CTX=4096` in `.env.example`.
- **FastEmbed Multilingual Model Validation:**
  - Verified native FastEmbed model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-dim, Apache 2.0). Downloaded and cached ONNX model weights locally. Confirmed exact 384 dimensions.
  - Documented model registry analysis: `intfloat/multilingual-e5-small` requires custom registry definition, whereas `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` runs out-of-the-box natively.
- **TASK-004 (MongoDB Async Module & Atlas Vector Search Verification):**
  - Created centralized configuration module [backend/app/core/config.py](file:///d:/project/DocuMind-AI/backend/app/core/config.py) using `pydantic-settings` reading from `.env` and `backend/.env`.
  - Implemented asynchronous database layer [backend/app/database/mongodb.py](file:///d:/project/DocuMind-AI/backend/app/database/mongodb.py) using official PyMongo Async API (`from pymongo import AsyncMongoClient`) with clean startup/shutdown hooks.
  - Successfully connected to live MongoDB Atlas M0 cluster and executed asynchronous `admin.command("ping")` (`{'ok': 1}`).
  - Verified collection access on `documind_db` (`document_chunks`, `documents`, `users`).
  - Confirmed active Atlas Vector Search index `vector_index_chunks` (status: `READY`) on `document_chunks` with 384 dimensions, cosine similarity, and filter paths `org_id`, `workspace_id`, `document_id`.
  - Created automated verification test [backend/test_mongodb_atlas.py](file:///d:/project/DocuMind-AI/backend/test_mongodb_atlas.py).

---

## [0.2.0] - 2026-11-29

### Added
- **TASK-001 (Git & Root Configs):** Initialized Git repository, verified `.gitignore`, `.env.example`, and `README.md`. Ensured virtual environments, secrets, and raw uploaded binaries (`backend/storage/uploads/*`) are strictly excluded while retaining `.gitkeep`.
- **TASK-002 (Backend Dependency Setup):**
  - Created reproducible, pinned `backend/requirements.txt` with tested dependencies (FastAPI 0.165.0, PyMongo 4.20.2, FastEmbed 0.9.1, Pydantic 2.14.4, Uvicorn 0.55.0, pypdf 7.2.0, python-docx 1.2.0, python-jose 3.5.0, passlib 1.9.5, bcrypt 5.0.0, httpx 0.29.0).
  - Created `backend/test_verification.py` automated test suite to verify core imports, PyMongo Async API (`AsyncMongoClient`) async lifecycle, and FastEmbed 384-dimensional ONNX vector generation on CPU.

---

## [0.1.1] - 2026-11-29

### Changed
- **MongoDB Driver Migration:** Replaced deprecated Motor (EOL May 14, 2026) with the official **PyMongo Async API (`from pymongo import AsyncMongoClient`)** via `pymongo>=4.9.0,<5.0.0` across all architecture, setup, decisions, tasks, and documentation files.
- **Hardware Validation & Resource Bounds:** 
  - Distinguished Qwen2.5 3B on-disk model weight size (1.93 GB) from actual active runtime RAM consumption (~2.30 GB – 2.50 GB including KV-cache and computation buffers).
  - Explicitly locked context window configuration to `num_ctx: 4096` to keep KV-cache memory bounded (~200MB vs >1.2GB for 32K context).
  - Established realistic CPU inference speeds (8–15 tokens/sec sustained; TTFT 1.5s–2.5s on modern 4-core CPU).
  - Enforced strictly 1 active LLM generation stream on local 8GB setups via backend `asyncio.Semaphore(1)`.
- **Embedding Model Architecture Validation:**
  - Documented FastEmbed integration for `intfloat/multilingual-e5-small` (384-dim, MIT) via custom dynamic ONNX registration with required `"passage: "` and `"query: "` prefixes.
  - Added tested, out-of-the-box native FastEmbed fallback: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-dim, Apache 2.0, symmetric prefix).

---

## [0.1.0] - 2026-11-29

### Added
- **Complete Software Project Documentation Pack:**
  - `docs/01_Product/PRD.md`: Comprehensive product vision, user personas, problem statement, feature classification (MVP, Phase 2, Future), and functional/non-functional requirements.
  - `docs/01_Product/user_flows.md`: Complete end-to-end user journeys with sequence diagrams for authentication, document ingestion, conversational RAG, citations, summarization, and RBAC.
  - `docs/01_Product/Acceptance_criteria.md`: BDD (Given-When-Then) acceptance criteria covering auth, tenant isolation, ingestion, chunking, vector search, RAG, citations, and 8GB RAM hardware compliance.
  - `docs/02_Design/Design.md`: UI/UX design specifications, Tailwind CSS color tokens, typography scales, wireframes for 3-column layout, citation drawer, and WCAG 2.1 AA accessibility guidelines.
  - `docs/03_Architecture/Architecture.md`: System topology, module boundaries, async REST API model, SSE streaming protocol, and Ollama integration architecture.
  - `docs/03_Architecture/Tech_stack.md`: Technical justifications, versions, and trade-off analysis for React, TypeScript, Vite, Tailwind, FastAPI, PyMongo, MongoDB Atlas, Ollama Qwen2.5 3B, and multilingual-e5-small.
  - `docs/03_Architecture/database_schema.md`: Complete BSON specifications, validation rules, relationships, tenant isolation invariant, and Atlas Vector Search index definition (`vector_index_chunks`, 384 dimensions).
  - `docs/03_Architecture/API_documentation.md`: Full OpenAPI 3.1 REST API specification and Server-Sent Events (SSE) data contract.
  - `docs/04_Development/Tasks.md`: Phase-wise implementation roadmap spanning Phase 0 through Phase 7 with task IDs, priorities, dependencies, and acceptance criteria references.
  - `docs/04_Development/DEVELOPMENT_SETUP.md`: Step-by-step local workstation installation guide covering Ollama setup, MongoDB Atlas configuration, Python backend, React frontend, and 8GB RAM memory optimization rules.
  - `docs/04_Development/TESTING_STRATEGY.md`: Multi-tier testing pyramid covering unit tests, integration tests, tenant isolation audits, security checks, and automated AI quality benchmarks.
  - `docs/04_Development/DECISIONS.md`: Ten Architecture Decision Records (ADR 001 - ADR 010) establishing architectural precedents.
  - `docs/05_AI_Engineering/RAG_PIPELINE.md`: Complete 16-step ingestion, retrieval, context assembly, and citation lifecycle.
  - `docs/05_AI_Engineering/MODEL_CARDS_AND_LICENSES.md`: Formal model cards for Qwen2.5 3B Instruct and multilingual-e5-small, including licensing compliance matrix.
  - `docs/05_AI_Engineering/AI_EVALUATION.md`: RAG Triad evaluation metrics (Context Relevance, Faithfulness, Answer Relevance), HitRate@5, and automated evaluation framework.
  - `docs/06_Deployment/DEPLOYMENT.md`: Multi-stage Dockerfiles for backend and frontend, `docker-compose.yml`, Nginx reverse proxy configuration, and cloud hosting guides.
  - `docs/07_Security/SECURITY.md`: Zero Trust security architecture, bcrypt password hashing, JWT session lifecycle, tenant isolation invariant, file validation, and prompt injection defenses.
- **Root Project Infrastructure:**
  - `README.md`: Central repository overview, badges, architectural diagrams, documentation sitemap, and quick start guide.
  - `ANTIGRAVITY_PROMPT.md`: Master operating prompt and developer directive enforcing the 15 mandatory Antigravity development rules.
  - `.env.example`: Comprehensive environment configuration template.
  - `.gitignore`: Production-grade ignore rules for Python, Node.js, Vite, virtual environments, storage uploads, and secrets.
