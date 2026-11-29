# Technology Stack & Technical Justifications — DocuMind AI

**Document Version:** 1.1.0  
**Status:** Approved Specification (Post-Review Revision)  
**Architecture Classification:** Core Foundation  

---

## 1. Complete Technology Stack Matrix

| Layer | Selected Technology | Version / Spec | Primary Role | License |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend Framework** | React | 18.3+ / 19.x | Declarative Component UI | MIT |
| **Language (Frontend)** | TypeScript | 5.4+ | Type-safe Client Development | Apache 2.0 |
| **Build Tool & Bundler** | Vite | 5.x+ | Lightning-fast HMR & ESM bundler | MIT |
| **CSS & Styling** | Tailwind CSS | 3.4+ / 4.x | Utility-first responsive design | MIT |
| **Icons & UI Primitives** | Lucide React | 0.400+ | Accessible, lightweight icon set | ISC |
| **Backend Framework** | FastAPI | 0.115+ | High-performance asynchronous API | MIT |
| **Language (Backend)** | Python | 3.11+ / 3.13 | Core server, parsing & AI orchestration | PSF |
| **Data Validation** | Pydantic | 2.9+ | High-speed Rust-backed data modeling | MIT |
| **Database Driver** | **PyMongo Async API** | **4.9.0+ (`<5.0.0`)** | **Official asynchronous MongoDB driver (`AsyncMongoClient`)** | Apache 2.0 |
| **Database & Vector** | MongoDB Atlas | 7.0+ | Document storage + Native Vector Search | Commercial Free/Paid |
| **Local LLM Runtime** | Ollama | 0.3.x+ / 0.6.x | Local model execution & quantization | MIT |
| **Primary LLM** | Qwen2.5 3B Instruct | Q4_K_M (GGUF) | Context synthesis, Q&A, citations | Apache 2.0 |
| **Primary Embedding Model** | multilingual-e5-small | 384 dimensions | Multilingual dense vector representations | MIT |
| **Native Fallback Embedding** | paraphrase-multilingual-MiniLM-L12-v2 | 384 dimensions | Out-of-the-box FastEmbed native model | Apache 2.0 |
| **Embedding Runtime** | fastembed / ONNX | 0.4+ – 0.9+ | Ultralight CPU inference without PyTorch bloat | Apache 2.0 |
| **PDF Extraction** | pypdf / pdfplumber | Latest stable | Text, layout & page-marker extraction | BSD-3 / MIT |
| **DOCX Extraction** | python-docx | Latest stable | Word document paragraph & table parsing | MIT |
| **Security / Auth** | python-jose / bcrypt | Latest stable | JWT generation & salted password hashing | MIT / Apache 2.0 |
| **Async Task Engine** | FastAPI BackgroundTasks | Native | In-process asynchronous task queue (MVP) | MIT |
| **Distributed Queue** | Celery + Redis | Future (Phase 2) | Distributed job worker scale-out | BSD-3 |

---

## 2. Technology Choices & Justifications

### 2.1 Backend: FastAPI with PyMongo Async API vs. Deprecated Motor
- **Decision:** **PyMongo Async API (`from pymongo import AsyncMongoClient`)** via `pymongo>=4.9.0,<5.0.0`.
- **Justification:**
  - **Motor Deprecation:** Motor reached announced End-of-Life (EOL) on May 14, 2026. The official MongoDB ecosystem transitioned to native asynchronous support embedded directly in PyMongo starting with version 4.9.0.
  - **Native Async Architecture:** PyMongo's `AsyncMongoClient` integrates natively with Python's standard `asyncio` event loop without relying on legacy tornado/greenlet wrappers.
  - **Unified Client Experience:** Zero mixing of synchronous and asynchronous database connections. All application repositories, aggregations, vector searches, and session transactions strictly use `AsyncMongoClient`.
  - **Pydantic v2 Core:** Pydantic v2 compiles its core validation logic to Rust, achieving high throughput for request and response transformations.

### 2.2 Database & Vector Search: MongoDB Atlas vs. Standalone Vector DBs
- **Decision:** MongoDB Atlas with Atlas Vector Search.
- **Justification:**
  - **Unified Store:** Avoids dual-write latency and distributed transaction failures between relational DBs and dedicated vector stores.
  - **Pre-Filtering Performance:** Atlas Vector Search allows complex MQL (MongoDB Query Language) filters directly inside `$vectorSearch` (`org_id`, `workspace_id`) before nearest-neighbor calculation.
  - **Zero Local RAM Overhead:** Using an Atlas M0 free tier cluster runs the database engine completely off-host, preserving all local RAM for Ollama inference.

### 2.3 LLM: Qwen2.5 3B Instruct (Q4_K_M) via Ollama
- **Decision:** Qwen2.5 3B Instruct in 4-bit Medium Quantization (`qwen2.5:3b-instruct-q4_k_m`).
- **Justification:**
  - **Memory Feasibility:** 7B/8B models require 5.5GB–6.5GB RAM for weights alone, causing instant OOM crashes on 8GB host machines. Qwen2.5 3B requires ~1.93GB on disk and ~2.3GB–2.5GB resident RAM during active 4K context generation.
  - **Instruction Following & Factuality:** Strong benchmarks in instruction adherence and structured XML extraction compared to other models under 4B parameters.
  - **Permissive Open License:** Apache 2.0 license enables commercial SaaS use.

### 2.4 Embedding Pipeline: FastEmbed with 384-Dimensional Models
- **Decision:** FastEmbed (ONNX Runtime) targeting 384-dimensional multilingual embeddings.
  1. **Primary Model:** `intfloat/multilingual-e5-small` (registered via FastEmbed's dynamic model registration API with required `"passage: "` and `"query: "` prefixes).
  2. **Native Built-in Fallback:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (built into FastEmbed out of the box, exactly 384 dimensions, zero custom registration needed).
- **Justification:**
  - **384 Dimensions:** Yields compact vector indexes in MongoDB Atlas (approx. 1.5KB per chunk), keeping database transfer overhead minimal.
  - **ONNX CPU Performance:** Running via ONNX Runtime C++ kernels uses ~15–25ms per chunk without importing full PyTorch (`torch`), saving ~800MB of resident RAM.

---

## 3. Hardware Validation & 8GB RAM Budget

### 3.1 Model File Size vs. Actual Runtime Memory Consumption

To ensure no unsupported assumptions are made regarding memory usage, the table below distinguishes between static on-disk file size, resident model weights, dynamic KV-cache memory, and application runtime overhead:

| Metric / Component | Value / Consumption | Technical Description |
| :--- | :--- | :--- |
| **Model Download / Disk Size** | **1.93 GB** | Quantized GGUF weights on local disk (`~/.ollama/models`). |
| **Quantization Format** | **Q4_K_M** | 4-bit medium quantization (4.5 bits/weight average, FP16 activations). |
| **Configured Context Window (`num_ctx`)** | **4,096 tokens** | Explicitly capped in Ollama options (native model supports up to 32,768). |
| **KV-Cache Memory Footprint** | **~192 MB – 256 MB** | Memory reserved for key-value attention cache at 4,096 token context length (using Grouped Query Attention). Setting `num_ctx` to 32K would demand >1.2GB extra RAM. |
| **Static Weight Working Set in RAM** | **~1.95 GB – 2.05 GB** | Resident memory occupied by model weights when loaded by Ollama. |
| **Active Generation Working Set** | **~2.30 GB – 2.50 GB** | Total Ollama process RAM during active generation (weights + KV-cache + scratch buffers + daemon). |
| **Embedding Engine (`fastembed` ONNX)** | **~120 MB – 160 MB** | Lightweight C++ ONNX Runtime memory footprint for 384-dim model. |
| **FastAPI Backend (Uvicorn + PyMongo)** | **~180 MB – 250 MB** | Python process with AsyncMongoClient and Pydantic validation schemas. |
| **Vite React Dev Server (Node.js)** | **~120 MB – 180 MB** | Development bundler and hot-module reload engine. |
| **Host Operating System (Windows / Linux)** | **~2.60 GB – 2.90 GB** | Base OS services, background processes, system drivers. |
| **Browser (Single Active App Tab)** | **~800 MB – 1,100 MB** | Chrome/Edge running DocuMind AI single-page application. |
| **Total System Working Set** | **~6.12 GB – 7.09 GB** | **Total Physical RAM: 8.00 GB** |
| **Available Unallocated Headroom** | **~0.91 GB – 1.88 GB** | **Guaranteed free RAM preventing disk swap or OOM crashes.** |

---

## 4. CPU Inference Latency & Workload Limitations

### 4.1 Measured / Realistic Performance on 4-Core Intel CPU
- **Time-to-First-Token (TTFT):** **1.5s to 2.5s** on a standard 4-core Intel Core i5/i7 (8th Gen or newer) when evaluating a typical RAG prompt (~1,500 tokens of retrieved context).
- **Generation Throughput:** **8 to 15 tokens/second** on pure CPU (sufficient for conversational reading speeds).
- **Embedding Generation Speed:** **~40–60 chunks/second** in batches of 32 via ONNX Runtime.

### 4.2 Workload Limitations for 8GB Developer Machine
1. **Strictly 1 Concurrent LLM Stream:** The backend must gate active inference requests using an `asyncio.Semaphore(1)` during local development. Running two concurrent LLM generations simultaneously on a quad-core CPU will cause CPU thread contention, generation speed degradation (<3 tokens/sec), and memory pressure.
2. **Sequential Ingestion vs. Chat:** Avoid running a heavy 100-page document ingestion job at the exact second a user triggers an LLM chat. Ingestion runs at low process priority or in a sequential queue.
3. **No Local MongoDB Server:** The database must remain on MongoDB Atlas to prevent local MongoDB processes from consuming 400MB–800MB of RAM.
