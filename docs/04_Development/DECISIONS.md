# Architecture Decision Records (ADRs) — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Living Engineering Record  
**Standard:** Michael Nygard ADR Template  

---

## Index of Architectural Decisions

- [ADR-001: FastAPI with Asynchronous Architecture](#adr-001-fastapi-with-asynchronous-architecture)
- [ADR-002: MongoDB Atlas + Native Vector Search vs. Dedicated Vector DB](#adr-002-mongodb-atlas--native-vector-search-vs-dedicated-vector-db)
- [ADR-003: Ollama with Qwen2.5 3B Instruct for Local LLM Inference](#adr-003-ollama-with-qwen25-3b-instruct-for-local-llm-inference)
- [ADR-004: multilingual-e5-small (384-dim) Embeddings via ONNX / fastembed](#adr-004-multilingual-e5-small-384-dim-embeddings-via-onnx--fastembed)
- [ADR-005: Multi-Tenant Isolation Strategy (Pooled DB with Tenant Discriminators)](#adr-005-multi-tenant-isolation-strategy-pooled-db-with-tenant-discriminators)
- [ADR-006: Document Binary Storage (Local FS / Object Storage vs. MongoDB GridFS)](#adr-006-document-binary-storage-local-fs--object-storage-vs-mongodb-gridfs)
- [ADR-007: Chunking Strategy (Recursive Splitting with Header Injection)](#adr-007-chunking-strategy-recursive-splitting-with-header-injection)
- [ADR-008: Hardware Mitigations for 8GB RAM & CPU-only Workstations](#adr-008-hardware-mitigations-for-8gb-ram--cpu-only-workstations)
- [ADR-009: Ingestion Queue Architecture (FastAPI BackgroundTasks vs. Celery/Redis)](#adr-009-ingestion-queue-architecture-fastapi-backgroundtasks-vs-celeryredis)
- [ADR-010: Streaming Protocol (Server-Sent Events vs. WebSockets)](#adr-010-streaming-protocol-server-sent-events-vs-websockets)

---

### ADR-001: FastAPI with PyMongo Async API (Replacing Deprecated Motor)
- **Status:** Accepted (Revised)
- **Date:** 2026-11-29
- **Context:** DocuMind AI requires an API server capable of handling streaming token generation, asynchronous file parsing, and non-blocking database queries without thread starvation. The legacy driver Motor reached announced End-of-Life (EOL) on May 14, 2026.
- **Decision:** Use **FastAPI** with Python 3.11+ and the **official PyMongo Async API (`from pymongo import AsyncMongoClient`)** via `pymongo>=4.9.0,<5.0.0`.
- **Consequences:**
  - *Pros:* Native asynchronous MongoDB driver supported directly by MongoDB Inc.; native `asyncio` integration; avoids deprecated third-party wrappers; Pydantic v2 Rust-backed data validation; high concurrency for SSE streaming.
  - *Cons:* Developers must ensure no synchronous PyMongo methods (`MongoClient`) are used, preserving pure asynchronous event loop execution.
- **Alternatives Considered:** Motor (rejected due to official May 14, 2026 deprecation/EOL), Flask (synchronous by default), Django Ninja (heavier footprint).

---

### ADR-002: MongoDB Atlas + Native Vector Search vs. Dedicated Vector DB
- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** The application needs both relational/document storage (users, documents, messages) and vector index retrieval for 384-dimensional chunk embeddings.
- **Decision:** Use **MongoDB Atlas with Atlas Vector Search** as a unified data store.
- **Consequences:**
  - *Pros:* Single database cluster; eliminates dual-write drift and sync bugs; allows metadata pre-filtering (filtering by `org_id` and `workspace_id` directly in vector queries); free cloud tier (M0) consumes 0 MB of local workstation RAM.
  - *Cons:* Atlas Vector Search requires network connectivity to Atlas; local development relies on internet access or an Atlas CLI local container.
- **Alternatives Considered:** Chroma (local RAM usage ~400MB), Pinecone (external proprietary SaaS with separate billing), PostgreSQL + pgvector (heavier local RAM footprint).

---

### ADR-003: Ollama with Qwen2.5 3B Instruct for Local LLM Inference
- **Status:** Accepted (Revised)
- **Date:** 2026-11-29
- **Context:** Strict requirements mandate complete data sovereignty without sending data to public cloud LLMs, while operating on an 8GB RAM CPU development machine.
- **Decision:** Deploy **Qwen2.5 3B Instruct** in 4-bit Medium Quantization (`qwen2.5:3b-instruct-q4_k_m`) via local **Ollama daemon**.
- **Consequences:**
  - *Pros:* Download size on disk is 1.93 GB; actual runtime RAM consumption during active 4096-token generation is ~2.30 GB – 2.50 GB (including ~200MB KV cache); Apache 2.0 license; sustained CPU generation speed of ~8–15 tokens/s; Time-to-First-Token (TTFT) ~1.5s–2.5s on 4-core Intel CPU.
  - *Cons:* CPU-only inference cannot sustain multiple parallel generations simultaneously; strictly requires request serialization (`asyncio.Semaphore(1)`).
- **Alternatives Considered:** Llama-3.1-8B (requires ~6GB RAM, exceeding 8GB total system RAM), Phi-3.5-mini (3.8B, slightly higher memory overhead).

---

### ADR-004: multilingual-e5-small (384-dim) & Native FastEmbed Fallback
- **Status:** Accepted (Revised)
- **Date:** 2026-11-29
- **Context:** Local embedding generation must be fast, accurate, multilingual, 384 dimensions, and consume minimal RAM on CPU.
- **Decision:** Target `intfloat/multilingual-e5-small` via FastEmbed ONNX Runtime (using dynamic custom model registration with `"passage: "` and `"query: "` prefixes). Provide `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-dim, 50+ languages, Apache 2.0) as a tested out-of-the-box native fallback recognized directly by FastEmbed.
- **Consequences:**
  - *Pros:* 384 dimensions produce compact vector storage indexes in Atlas; fast CPU inference (~15–25ms/chunk); resident RAM footprint under 160MB; avoids importing 800MB PyTorch binary; zero changes to Atlas Vector Search index schema if switching between the two 384-dim models.
  - *Cons:* `multilingual-e5-small` requires explicit `"passage: "` and `"query: "` prefix handling.
- **Alternatives Considered:** `all-MiniLM-L6-v2` (poor non-English performance), `intfloat/multilingual-e5-large` (1024-dim, exceeds 384-dim index design).

---

### ADR-005: Multi-Tenant Isolation Strategy (Pooled DB with Tenant Discriminators)
- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** Enterprise SaaS architecture requires strict isolation between different tenant organizations.
- **Decision:** Implement **Pooled Multi-Tenancy with Tenant Discriminators (`org_id`)** across all collections and vector search queries.
- **Consequences:**
  - *Pros:* Low infrastructure cost; scales easily on shared Atlas tier; simplified schema migrations.
  - *Cons:* All queries must strictly enforce `{ "org_id": tenant_id }` via automated dependency injection to prevent cross-tenant data leaks.
- **Alternatives Considered:** Database-per-tenant (cost-prohibitive on managed cloud databases), Schema-per-tenant.

---

### ADR-006: Document Binary Storage (Local FS / Object Storage vs. MongoDB GridFS)
- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** Uploaded files (PDFs, DOCX) must be stored reliably for raw viewing, re-parsing, and text extraction.
- **Decision:** Store binary files on **Local Filesystem for development (`backend/storage/uploads/`)**, architected for seamless abstraction to **Cloud Object Storage (AWS S3 / MinIO / GCS) in production**. Explicitly **reject MongoDB GridFS**.
- **Consequences:**
  - *Pros:* Prevents bloating MongoDB Atlas storage (which is limited to 512MB on free M0 tier); allows native OS byte-range streaming; enables clean backup separation.
  - *Cons:* Local filesystem storage is node-bound in dev; requires mounting persistent volumes or configuring S3 in multi-container production environments.
- **Alternatives Considered:** MongoDB GridFS (rejected because storing 20 PDFs rapidly exhausts Atlas M0 free tier).

---

### ADR-007: Chunking Strategy (Recursive Splitting with Header Injection)
- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** Text chunks must preserve contextual coherence while staying within embedding model limits (512 tokens).
- **Decision:** Use **Recursive Character Splitting** (chunk size: 512 tokens, overlap: 100 tokens) with Markdown structure awareness and document/page header injection.
- **Consequences:**
  - *Pros:* Boundaries preserve natural paragraphs and sentence endings; overlap prevents context truncation across chunk borders; injected headers provide document and page provenance to the embedding vector.
  - *Cons:* Header injection consumes ~15-20 tokens of the 512-token budget per chunk.
- **Alternatives Considered:** Fixed-character splitting (cuts words and sentences in half), Paragraph-only splitting (highly variable chunk sizes).

---

### ADR-008: Hardware Mitigations for 8GB RAM & CPU-only Workstations
- **Status:** Accepted (Revised)
- **Date:** 2026-11-29
- **Context:** The developer workstation has 8GB RAM and an Intel integrated GPU without dedicated VRAM.
- **Decision:** Enforce five strict hardware rules:
  1. Ollama context window capped at `num_ctx: 4096` (limiting KV-cache to ~200MB instead of >1.2GB for 32K context).
  2. Embeddings powered by ONNX Runtime (`fastembed`) maintaining a RAM footprint under 160MB.
  3. MongoDB Atlas used remotely off-host to preserve 400MB–800MB of local RAM.
  4. Workstation concurrency gated via `asyncio.Semaphore(1)`: strictly 1 active LLM generation at a time.
  5. Ingestion processing executed sequentially in batches of 32 chunks to eliminate memory spikes.
- **Consequences:**
  - *Pros:* Combined memory usage of all DocuMind AI processes remains under 3.5 GB RAM, guaranteeing >1.0 GB of unallocated OS headroom on an 8GB workstation.
  - *Cons:* Processing speed is bounded by CPU core count; context window is capped at 4K tokens rather than 32K; concurrent generation requests are queued.

---

### ADR-009: Ingestion Queue Architecture (FastAPI BackgroundTasks vs. Celery/Redis)
- **Status:** Accepted (Phase-Wise)
- **Date:** 2026-11-29
- **Context:** Ingestion of a 20-page PDF takes ~10–15 seconds. This cannot block the HTTP request thread.
- **Decision:** Use **FastAPI `BackgroundTasks` for MVP**, designing service functions to be modular drop-ins for **Celery + Redis in Phase 2**.
- **Consequences:**
  - *Pros:* Zero additional infrastructure overhead (no Redis/RabbitMQ containers in MVP); saves ~200MB RAM on developer workstation.
  - *Cons:* BackgroundTasks run in the same process; server restart drops queued tasks (mitigated by setting document status to `FAILED` or `PENDING` on startup recovery).
- **Alternatives Considered:** Celery + Redis from Day 1 (rejected for MVP due to 8GB RAM constraints).

---

### ADR-010: Streaming Protocol (Server-Sent Events vs. WebSockets)
- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** Chat response generation must stream token-by-token from Ollama to the React frontend.
- **Decision:** Use **Server-Sent Events (SSE)** via HTTP/1.1 or HTTP/2.
- **Consequences:**
  - *Pros:* Unidirectional streaming fits the LLM generation model perfectly; native browser `EventSource` / `fetch` readable streams; standard HTTP auth headers; simpler reconnection and load balancing than WebSockets.
  - *Cons:* Client cannot send multiplexed messages over the same stream (client sends questions via standard POST, server responds via SSE).
- **Alternatives Considered:** WebSockets (unnecessary protocol overhead and complex state management for unidirectional LLM generation).
