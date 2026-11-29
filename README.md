# DocuMind AI

**Enterprise Document Intelligence & Conversational RAG Platform**

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI_0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PyMongo Async](https://img.shields.io/badge/Driver-PyMongo_Async_4.9+-47A248.svg?logo=mongodb&logoColor=white)](https://pymongo.readthedocs.io)
[![React](https://img.shields.io/badge/Frontend-React_18%2F19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/Language-TypeScript_5.4+-3178C6.svg?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![MongoDB Atlas](https://img.shields.io/badge/Database-MongoDB_Atlas_Vector_Search-47A248.svg?logo=mongodb&logoColor=white)](https://www.mongodb.com/products/platform/atlas-vector-search)
[![Ollama](https://img.shields.io/badge/Local_LLM-Ollama_(Qwen2.5_3B)-black.svg)](https://ollama.com)
[![Embeddings](https://img.shields.io/badge/Embeddings-multilingual--e5--small_(384_dim)-blue.svg)](https://huggingface.co/intfloat/multilingual-e5-small)
[![Hardware Budget](https://img.shields.io/badge/Hardware-8GB_RAM_CPU_Optimized-orange.svg)](#hardware-budget--constraints)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

---

## 1. Overview & Vision

**DocuMind AI** is an open-source, enterprise-grade Document Intelligence and Conversational Retrieval Platform. It allows organizations to upload, parse, semantically index, and interact with complex business documents (contracts, financial reports, technical manuals, compliance SOPs) using **locally hosted open-weight AI models** and Retrieval-Augmented Generation (RAG).

Unlike cloud-dependent RAG solutions, DocuMind AI guarantees **100% data sovereignty and air-gapped privacy** by executing inference locally via Ollama (`Qwen2.5 3B Instruct`) and embedding generation via `multilingual-e5-small`. Zero proprietary corporate data is ever sent to third-party public AI endpoints.

---

## 2. Key Capabilities

- **Zero Cloud LLM Leakage:** Complete local inference on CPU/GPU via Ollama.
- **Deterministic Citations:** Every AI statement includes clickable citation tags `[Doc: X, Page: Y]` that highlight the exact source chunk in a slide-over document drawer.
- **Enterprise Multi-Tenancy:** Scoped by organization (`org_id`) and workspace (`workspace_id`) with strict database and vector isolation.
- **Multi-Format Ingestion:** Robust extraction for `.pdf`, `.docx`, and `.txt` files with magic byte validation and page boundary tracking.
- **Lightweight Hardware Footprint:** Specifically engineered to run smoothly on standard developer machines with **8GB RAM and integrated Intel graphics**.
- **Real-Time Token Streaming:** Server-Sent Events (SSE) deliver immediate conversational feedback on CPU hardware.
- **Single-Document Summaries:** Automated generation of structured executive summaries and bullet points.
- **Role-Based Access Control (RBAC):** `Owner`, `Admin`, `Member`, and `Viewer` permission hierarchies.

---

## 3. High-Level Architecture

```mermaid
flowchart LR
    subgraph Client["Frontend (Vite + React + TS)"]
        UI["Web Dashboard\n& Chat Canvas"]
        Drawer["Citation Drawer\n& Excerpt Viewer"]
    end

    subgraph Server["Backend API (FastAPI)"]
        AuthMiddleware["Tenant & Auth Guard"]
        Parser["Document Parser\n(pypdf / docx)"]
        Chunker["Recursive Chunker\n(512 tokens / 100 overlap)"]
        Embedder["Local Embedder\n(e5-small ONNX)"]
        RAG["RAG Orchestrator"]
    end

    subgraph Data["Persistence & Vector"]
        Atlas[("MongoDB Atlas\nVector Search")]
        Storage[("Local Storage / S3")]
    end

    subgraph AI["Local AI Inference"]
        Ollama["Ollama Engine\n(Qwen2.5 3B Instruct)"]
    end

    UI --> AuthMiddleware
    AuthMiddleware --> Parser
    Parser --> Chunker
    Chunker --> Embedder
    Embedder --> Atlas
    Parser --> Storage

    UI --> RAG
    RAG --> Embedder
    RAG --> Atlas
    RAG --> Ollama
    Ollama --> UI
    Atlas --> Drawer
```

---

## 4. Documentation Index

The project documentation in `docs/` serves as the single source of truth for all design and engineering decisions:

```
docs/
├── 01_Product/
│   ├── PRD.md                     # Product vision, personas, requirements & release tiers
│   ├── user_flows.md              # User journeys, data transitions & sequence diagrams
│   └── Acceptance_criteria.md     # BDD testable acceptance conditions across modules
│
├── 02_Design/
│   └── Design.md                  # UI/UX design system, Tailwind tokens & wireframes
│
├── 03_Architecture/
│   ├── Architecture.md            # System architecture, module boundaries & data flows
│   ├── Tech_stack.md              # Technology justifications & trade-off analysis
│   ├── database_schema.md         # MongoDB collections, indexes & Atlas Vector Search
│   └── API_documentation.md       # Complete OpenAPI REST endpoints & SSE protocols
│
├── 04_Development/
│   ├── Tasks.md                   # Phase-wise implementation roadmap & task backlog
│   ├── DEVELOPMENT_SETUP.md       # Step-by-step local workstation installation guide
│   ├── TESTING_STRATEGY.md        # Unit, integration, security & AI evaluation tests
│   └── DECISIONS.md               # Architecture Decision Records (ADR 001 - ADR 010)
│
├── 05_AI_Engineering/
│   ├── RAG_PIPELINE.md            # 16-step ingestion, retrieval & citation lifecycle
│   ├── MODEL_CARDS_AND_LICENSES.md# Qwen2.5 3B & e5-small model specs and compliance
│   └── AI_EVALUATION.md           # RAG Triad benchmarks, HitRate@5 & faithfulness
│
├── 06_Deployment/
│   └── DEPLOYMENT.md              # Docker, Docker Compose, Nginx & cloud hosting
│
└── 07_Security/
    └── SECURITY.md                # Threat modeling, tenant isolation & prompt safety
```

---

## 5. Hardware Budget & Constraints

DocuMind AI is strictly designed to operate within an **8GB RAM workstation** (Intel integrated graphics, CPU-only) during local development:

| Process / Component | Memory Footprint (RAM) | Execution Medium | Notes |
| :--- | :---: | :--- | :--- |
| **Operating System (Windows / Linux)** | ~2.60 – 2.90 GB | Host OS | Base system services |
| **Ollama Daemon (`qwen2.5:3b` Q4_K_M)** | **~2.30 – 2.50 GB** | Local CPU | **1.93 GB file size on disk**; ~2.3GB RAM resident with 4096-token KV cache |
| **FastAPI Backend + PyMongo Async + fastembed** | ~0.25 – 0.35 GB | Python Runtime | ONNX Runtime CPU execution without PyTorch |
| **Vite Dev Server (Frontend)** | ~0.10 – 0.18 GB | Node.js Runtime | Lightweight dev server |
| **Web Browser (Active Chat Tab)** | ~0.80 – 1.10 GB | Chrome / Edge | Client dashboard and streaming interface |
| **Total Resident Memory** | **~6.05 – 7.03 GB** | **Headroom: > 0.97 – 1.95 GB Free** | **Guaranteed free RAM preventing OS paging** |

> [!NOTE]
> **Workload Limitation:** On CPU-only 8GB setups, Ollama is gated via `asyncio.Semaphore(1)` to strictly **1 active generation stream at a time**, delivering sustained throughput of 8–15 tokens/sec without CPU starvation.

---

## 6. Quick Start

### 6.1 Prerequisites
- Python 3.11+, Node.js 20+, Git
- Ollama installed (`ollama pull qwen2.5:3b`)
- MongoDB Atlas free cluster URI

### 6.2 Backend Launch
```powershell
cd backend
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```
- Swagger API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 6.3 Frontend Launch
```powershell
cd frontend
npm install
npm run dev -- --port 5173
```
- Web UI: [http://localhost:5173](http://localhost:5173)

---

## 7. License

DocuMind AI is open-source software licensed under the [Apache License 2.0](LICENSE).
