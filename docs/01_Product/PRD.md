# Product Requirements Document (PRD) — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved for Architecture & Implementation  
**Classification:** Core Specification  
**Target Environment:** Local CPU-Constrained Development (8GB RAM) to Scalable Cloud SaaS  

---

## 1. Executive Summary & Product Vision

### 1.1 Vision
**DocuMind AI** is an enterprise-grade Document Intelligence and Conversational Retrieval Platform. It empowers organizations to securely ingest, parse, semantically index, and converse with high-value business documents (PDF, DOCX, TXT, and scanned files) using locally hosted open-weight AI models. 

By running on local inference via Ollama (`Qwen2.5 3B Instruct`) and local embedding models (`multilingual-e5-small`), DocuMind AI guarantees complete data sovereignty and air-gapped privacy without sending proprietary corporate data to external third-party LLM APIs. At the same time, it provides enterprise multi-tenancy, strict role-based access control (RBAC), and verifiable citation mechanisms down to page numbers and chunk offsets.

### 1.2 Core Value Propositions
1. **Absolute Privacy & Data Sovereignty:** Zero reliance on proprietary cloud LLM APIs (e.g., OpenAI, Anthropic). All embedding and language generation happen within the organization's controlled perimeter.
2. **Deterministic Citations:** Every AI-generated claim is grounded in retrieved source context, accompanied by verifiable citations linked directly to document passages and page coordinates.
3. **Hardware Accessibility:** Engineered specifically to run smoothly on resource-constrained commodity developer machines (8GB RAM, CPU-only inference) during development, while architecturally prepared for horizontal containerized cloud scaling.
4. **Enterprise Multi-Tenancy:** Robust organization and workspace isolation built into the data layer, ensuring tenant A can never retrieve or bleed vectors or text into tenant B.

---

## 2. Problem Statement & Market Opportunity

Modern enterprises operate on vast libraries of unstructured business documents—contracts, technical specifications, financial audits, medical records, and compliance standard operating procedures (SOPs). 

1. **Information Silos & Search Inefficiency:** Traditional keyword or regex searches fail to comprehend semantic synonyms, intent, cross-document relationships, and contextual subtleties.
2. **Data Leakage Risks:** Strict regulatory environments (GDPR, HIPAA, SOC 2, ISO 27001) prevent companies from transmitting sensitive proprietary data across public cloud AI endpoints.
3. **The "Toy RAG" Problem:** Most existing open-source RAG projects are brittle Python scripts lacking multi-tenancy, atomic chunking, background job queues, citation traceability, and robust production-grade web interfaces.
4. **Hallucination & Lack of Trust:** Unverified LLM outputs generate hallucinations without traceable proofs, destroying trust among business analysts, legal teams, and executives.

DocuMind AI bridges this gap with a production-grade, architected SaaS platform designed from day one around reliability, safety, and verifiable local intelligence.

---

## 3. Target User Personas

| Persona | Role & Context | Core Goals & Needs | Primary Pain Points |
| :--- | :--- | :--- | :--- |
| **Org Administrator** *(e.g., IT / Security Lead)* | Manages company workspaces, user seats, API credentials, and overall compliance. | Enforce strict RBAC, audit user access, verify that no data leaves premises, monitor compute and storage consumption. | Vulnerabilities from untracked APIs, multi-tenant data leaks, uncontrolled cloud billing. |
| **Knowledge Worker / Analyst** *(e.g., Legal, Finance, Engineer)* | Daily user uploading multi-page contracts, research whitepapers, and operational reports. | Rapidly query long documents, extract tabular data, compare contract versions, receive accurate citations. | Manual reading of 100+ page PDFs, missed clauses, unverified summaries. |
| **Workspace Viewer** *(e.g., Auditor, Client Stakeholder)* | Consumes generated answers, reports, and verified references with read-only access. | Review documented findings, inspect citations, ensure compliance without modifying workspace data. | Inability to verify where answers came from, risk of accidental document deletion. |

---

## 4. Product Requirements & Feature Matrix

Features are classified into three strict release tiers:
- **MVP (Minimum Viable Product):** Core end-to-end functionality required for production release on local 8GB RAM setups.
- **Phase 2 (Fast Follow):** Collaborative features, document diffing, enhanced OCR, and background worker queues.
- **Future Enhancements:** Advanced reranking, multimodal vision LLMs, and enterprise connectors.

### 4.1 Feature Breakdown

| Feature ID | Feature Name | Description | Tier | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **FEAT-AUTH-01** | User Registration & Auth | Email/password sign-up, login with JWT bearer tokens, bcrypt password hashing. | MVP | P0 |
| **FEAT-TENANT-01** | Multi-Tenancy & Workspaces | Organization creation, workspace scoping, and complete data isolation at the DB layer. | MVP | P0 |
| **FEAT-RBAC-01** | Role-Based Access Control | Hierarchical roles: `Owner`, `Admin`, `Member`, `Viewer` with granular route permissions. | MVP | P0 |
| **FEAT-DOC-01** | Multi-format File Ingestion | Upload support for PDF, DOCX, and TXT files with MIME verification and size limits (max 25MB). | MVP | P0 |
| **FEAT-DOC-02** | Text Parsing & Cleaning | Clean extracted text, strip control characters, normalize whitespace, extract page metadata. | MVP | P0 |
| **FEAT-AI-01** | Local Embedding Generation | Embed text chunks using `multilingual-e5-small` (384 dimensions) via local Python pipeline. | MVP | P0 |
| **FEAT-VEC-01** | Vector Indexing & Search | Vector storage in MongoDB Atlas with Vector Search index and cosine similarity search. | MVP | P0 |
| **FEAT-RAG-01** | Contextual RAG Q&A | Augmented query retrieval, context assembly, and answer generation via local `Qwen2.5 3B`. | MVP | P0 |
| **FEAT-CITE-01** | Verifiable Citations | Inline citation tags `[Doc: X, Page: Y]` with direct source snippet viewing in the UI. | MVP | P0 |
| **FEAT-CHAT-01** | Conversational Chat & History | Multi-turn chat sessions with persistent MongoDB conversation and message threads. | MVP | P0 |
| **FEAT-SUMM-01** | Single-Document Summary | Automated generation of structured executive summaries and key bullet takeaways. | MVP | P1 |
| **FEAT-META-01** | Metadata & Tag Filtering | Filter vector queries by workspace, document category, date range, and custom tags. | MVP | P1 |
| **FEAT-ASYNC-01** | Async Processing Pipeline | Background task execution for heavy parsing and embedding to keep HTTP APIs responsive. | MVP | P1 |
| **FEAT-ERR-01** | Structured Error Handling | Normalized API error responses, validation failure messaging, and UI toast alerts. | MVP | P1 |
| **FEAT-OCR-01** | OCR for Scanned Documents | Tesseract OCR extraction for image-only scanned PDFs and embedded document images. | Phase 2 | P1 |
| **FEAT-COMP-01** | Cross-Document Comparison | Semantic diffing and comparative analysis between two versions of a document. | Phase 2 | P2 |
| **FEAT-ANLY-01** | Usage Tracking & Analytics | Track query latency, token usage, ingested document counts, and storage quotas. | Phase 2 | P2 |
| **FEAT-RERANK-01** | Neural Cross-Encoder Reranking| Integration of `bge-reranker-base` to optimize top-K retrieval accuracy. | Phase 2 | P2 |
| **FEAT-CONN-01** | External Cloud Connectors | Automated ingestion pipelines from Google Drive, Dropbox, and Microsoft SharePoint. | Future | P3 |
| **FEAT-VLM-01** | Multimodal Vision RAG | Visual question answering over embedded charts, diagrams, and complex tables. | Future | P3 |

---

## 5. Functional Requirements Specification

### 5.1 Document Ingestion & Processing
- The platform must reject unsupported file extensions and verify magic bytes (disallowing executable masquerading).
- Documents must be capped at 25MB per file for MVP to prevent memory exhaustion on 8GB host machines.
- Text extractors must preserve structural signals: page breaks, paragraphs, heading markers, and tables.
- Text must be partitioned into chunks using a recursive character splitter:
  - Target chunk size: **512 tokens (~1,500 characters)**.
  - Overlap: **100 tokens (~300 characters)** to maintain sentence and boundary continuity.
  - Each chunk must preserve parent references: `document_id`, `org_id`, `workspace_id`, `page_number`, `chunk_index`.

### 5.2 Retrieval & Generation (RAG)
- Query inputs must be converted to normalized dense embeddings with the exact required model prefix (e.g., `"query: "` for `multilingual-e5-small`).
- Retrieval must support metadata-scoped Vector Search in MongoDB Atlas (`$vectorSearch` stage).
- Dynamic top-K candidate retrieval: default top 5 relevant chunks.
- The system prompt must enforce groundedness:
  - *"Answer solely based on the provided context passages. If the context does not contain sufficient facts to answer, explicitly state that the documents do not provide the information. Never guess or hallucinate."*
- Citations must be parsed into interactive UI badges indicating source document title, page number, and chunk text.

### 5.3 Chat & Session Management
- Users can create multiple isolated chat sessions per workspace.
- A chat session can be scoped to either:
  1. A single active document.
  2. An entire workspace (multi-document search).
- Chat histories must be retained in MongoDB with message roles (`user`, `assistant`, `system`), token usage metadata, and referenced citations.

---

## 6. Non-Functional Requirements (NFRs)

### 6.1 Performance & Latency
- **Vector Search Latency:** Atlas vector retrieval must return top-5 results in under 300ms for collections under 100,000 chunks.
- **LLM Streaming Latency:** Time-to-First-Token (TTFT) via local Ollama `Qwen2.5 3B` on CPU must start within 2.0 seconds.
- **Generation Speed:** Minimum sustained generation throughput of 8-15 tokens/second on an Intel Core i5/i7 modern CPU.
- **Document Ingestion:** A 20-page text PDF must be parsed, chunked, embedded, and indexed in under 15 seconds.

### 6.2 Hardware & Resource Constraints (8GB RAM Target)
- Development environment verified memory footprint:
  - **Ollama (`Qwen2.5 3B` Q4_K_M GGUF, 1.93 GB on disk):** ~2.30 – 2.50 GB RAM resident during active 4096-token generation (including KV-cache).
  - **Embedding Pipeline (`multilingual-e5-small` / fallback native ONNX):** ~120 – 160 MB RAM resident via `fastembed`.
  - **FastAPI Backend + PyMongo Async API + Uvicorn:** ~180 – 250 MB RAM.
  - **Vite React Dev Server (Node.js):** ~120 – 180 MB RAM.
  - **Total System Working Set:** < 3.5 GB RAM allocated to DocuMind AI stack, leaving > 4.5 GB for OS, browser, and IDE.
  - **Concurrency Bound:** Strictly 1 active LLM generation stream on local 8GB CPU workstations (enforced via `asyncio.Semaphore(1)`).

### 6.3 Security & Data Protection
- **Password Security:** Salted hashes using bcrypt or Argon2 with high work factor.
- **Transport Security:** Strict HTTPS / WSS in production; local HTTP for development.
- **Tenant Isolation:** Enforced at both the query engine layer (mandatory `org_id` match) and MongoDB schema layer.
- **Prompt Injection Defense:** Strict separation between system instructions and retrieved document context using distinct XML delimiters (`<context>...</context>`).

### 6.4 Reliability & Observability
- All background failures (e.g., corrupted PDF, unreadable scan, embedding timeout) must transition document status to `FAILED` with human-readable error messages.
- Comprehensive structured JSON logging (Loguru / standard Python logging) capturing request IDs, endpoint durations, and model latencies.

---

## 7. Assumptions & Technical Dependencies

1. **Host Prerequisites:** Developer machine has Python 3.11+, Node.js 20+, and Ollama installed and functioning.
2. **MongoDB Atlas:** Connectivity to a MongoDB Atlas cluster (M0 free tier or higher) with Atlas Vector Search index enabled.
3. **Model Weight Availability:** `ollama pull qwen2.5:3b` executed prior to full RAG pipeline runtime.
4. **No Remote LLM Fallback (by default):** The platform operates completely self-contained. Any optional cloud LLM fallback is explicitly deferred to future releases.

---

## 8. Release Roadmap

```mermaid
flowchart LR
    A["MVP: Foundation & Core RAG\n(P0 Tasks)\n- Auth & Multi-Tenancy\n- PDF/DOCX/TXT Ingestion\n- Local e5 Embeddings\n- Atlas Vector Search\n- Qwen2.5 3B Chat & Citations"] --> B["Phase 2: Advanced Intelligence\n(P1/P2 Tasks)\n- Tesseract OCR\n- Document Comparison\n- Usage Analytics\n- Cross-Encoder Reranking"]
    B --> C["Phase 3: Enterprise Scale\n(Future Enhancements)\n- Cloud Connectors\n- Multimodal Vision VLM\n- Role Delegation & SSO"]
```
