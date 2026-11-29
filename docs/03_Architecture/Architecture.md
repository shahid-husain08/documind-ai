# System Architecture Specification — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved Architecture Blueprint  
**Target Platform:** Local Development (8GB RAM / CPU) to Cloud SaaS Deployment  

---

## 1. System Overview & Architectural Topology

DocuMind AI is architected as a modular, decoupled, multi-tenant system composed of a single-page application (SPA) frontend, an asynchronous REST API backend, a managed document database with integrated vector search (MongoDB Atlas), and a localized AI inference subsystem running on Ollama.

```mermaid
flowchart TB
    subgraph ClientLayer["Frontend Client Layer (Vite + React + TS)"]
        UI["Web Browser / Client UI"]
        ChatModule["Chat & Citation View"]
        DocModule["Document Manager"]
        AdminModule["Org & Workspace Admin"]
    end

    subgraph APILayer["Backend API Gateway (FastAPI / Uvicorn)"]
        AuthRouter["/api/v1/auth"]
        DocRouter["/api/v1/documents"]
        ChatRouter["/api/v1/chat"]
        AdminRouter["/api/v1/orgs"]
        
        SecurityMiddleware["Auth & Tenant Isolation Middleware"]
        BackgroundWorker["FastAPI BackgroundTasks / Celery Worker"]
    end

    subgraph Services["Core Application Services"]
        ParserService["Document Parser & Cleaner (pypdf/docx)"]
        ChunkerService["Recursive Chunking Service"]
        EmbedService["Local Embedding Engine (multilingual-e5-small)"]
        RAGService["RAG Pipeline & Context Assembler"]
        OllamaClient["Ollama Async HTTP Client"]
    end

    subgraph DataLayer["Persistence Layer (MongoDB Atlas)"]
        MongoUsers[("users & memberships")]
        MongoDocs[("documents")]
        MongoChunks[("document_chunks (Vector Index)")]
        MongoChat[("conversations & messages")]
        Storage[("Original Files: Local FS / GridFS")]
    end

    subgraph LocalAI["Local AI Inference Engine"]
        OllamaInstance["Ollama Daemon (localhost:11434)"]
        QwenModel["Qwen2.5 3B Instruct (Q4_K_M)"]
    end

    UI --> SecurityMiddleware
    SecurityMiddleware --> AuthRouter
    SecurityMiddleware --> DocRouter
    SecurityMiddleware --> ChatRouter
    SecurityMiddleware --> AdminRouter

    DocRouter --> BackgroundWorker
    BackgroundWorker --> ParserService
    ParserService --> ChunkerService
    ChunkerService --> EmbedService
    EmbedService --> MongoChunks
    DocRouter --> Storage

    ChatRouter --> RAGService
    RAGService --> EmbedService
    RAGService --> MongoChunks
    RAGService --> OllamaClient
    OllamaClient --> OllamaInstance
    OllamaInstance --> QwenModel

    AuthRouter --> MongoUsers
    DocRouter --> MongoDocs
    ChatRouter --> MongoChat
```

---

## 2. Frontend / Backend Communication Model

1. **Synchronous REST APIs (JSON over HTTP/2 or HTTP/1.1):**
   - Authentication, user management, workspace administration, and document metadata operations follow standard RESTful conventions.
   - Status codes: `200 OK`, `201 Created`, `202 Accepted` (for asynchronous ingestion jobs), `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `422 Unprocessable Entity`.
2. **Server-Sent Events (SSE) for Real-Time LLM Streaming:**
   - To deliver immediate conversational feedback on CPU hardware without waiting for full response synthesis, the chat endpoint `/api/v1/chat/conversations/{id}/messages` uses SSE (`text/event-stream`).
   - Events delivered:
     - `event: token`: Delivers generated text delta.
     - `event: citation`: Delivers verified citation structures after generation completes.
     - `event: error`: Delivers runtime failure notifications.
     - `event: done`: Signals stream termination.
3. **Optimistic UI & Polling for Ingestion:**
   - After file upload receives `202 Accepted`, frontend UI polls `GET /api/v1/documents/{id}/status` every 2 seconds until status transitions to `COMPLETED` or `FAILED`.

---

## 3. Backend Module Boundaries & Clean Architecture

The backend repository (`backend/app`) is organized according to clean separation of concerns:

```
backend/
├── app/
│   ├── api/
│   │   ├── dependencies.py      # Dependency injection (DB session, current user, tenant)
│   │   ├── middleware.py        # Request timing, CORS, tenant extraction
│   │   └── v1/
│   │       ├── auth.py          # User authentication & registration
│   │       ├── organizations.py # Org & workspace management
│   │       ├── documents.py     # Document upload, listing, status
│   │       ├── chat.py          # Conversational threads & streaming RAG
│   │       └── analytics.py     # Usage logs & metrics
│   ├── core/
│   │   ├── config.py            # Pydantic BaseSettings (env configs)
│   │   ├── security.py          # JWT creation/verification, bcrypt hashing
│   │   └── logging.py           # Structured JSON logger
│   ├── database/
│   │   ├── mongodb.py           # PyMongo AsyncMongoClient & database connection lifecycle
│   │   └── indexes.py           # Atlas index creation & vector search definitions
│   ├── models/
│   │   ├── user.py              # Pydantic domain models for users & auth
│   │   ├── organization.py      # Org, workspace, membership models
│   │   ├── document.py          # Document & chunk models
│   │   ├── chat.py              # Conversation, message, citation models
│   │   └── usage.py             # Usage log schemas
│   ├── services/
│   │   ├── document_parser.py   # PDF/DOCX/TXT extraction
│   │   ├── chunking_service.py  # Recursive character chunking
│   │   ├── embedding_service.py # fastembed / sentence-transformers interface
│   │   ├── vector_search.py     # MongoDB $vectorSearch query builder
│   │   ├── rag_service.py       # Context assembly & prompt synthesis
│   │   └── ollama_client.py     # Async HTTP client interfacing with Ollama
│   └── main.py                  # FastAPI application entry point
```

---

## 4. End-to-End Data Flow

### 4.1 Ingestion Flow
```mermaid
sequenceDiagram
    autonumber
    Client->>FastAPI: POST /documents (multipart)
    FastAPI->>FastAPI: Validate magic bytes & size (<= 25MB)
    FastAPI->>MongoDB: Insert doc record (status: "PROCESSING")
    FastAPI-->>Client: 202 Accepted {id: doc_123}
    
    FastAPI->>Worker: Dispatch Background Task (doc_123)
    Worker->>Parser: Extract text (pypdf/docx)
    Parser-->>Worker: Cleaned text with page markers
    Worker->>Chunker: Split into 512-token chunks (100 overlap)
    Chunker-->>Worker: List of Chunk objects
    Worker->>Embedder: Batch embed chunks ("passage: " prefix)
    Embedder-->>Worker: Array of 384-dimensional float arrays
    Worker->>MongoDB: Bulk insert to `document_chunks`
    Worker->>MongoDB: Update doc status: "COMPLETED", chunk_count: N
```

### 4.2 RAG Retrieval & Inference Flow
```mermaid
sequenceDiagram
    autonumber
    Client->>FastAPI: POST /chat/messages (SSE stream request)
    FastAPI->>Auth: Validate JWT & extract org_id, workspace_id
    FastAPI->>MongoDB: Store user query in `messages`
    FastAPI->>Embedder: Embed query ("query: " prefix)
    Embedder-->>FastAPI: 384-dim query vector
    
    FastAPI->>MongoDB: Run $vectorSearch (filter: {org_id, workspace_id}, k=5)
    MongoDB-->>FastAPI: Top 5 chunk passages + metadata
    
    FastAPI->>RAG: Construct prompt (System guardrails + Context + Query)
    FastAPI->>Ollama: POST /api/generate (stream: true)
    
    loop Stream Response
        Ollama-->>FastAPI: Token chunk
        FastAPI-->>Client: SSE data: {token: "..."}
    end
    
    FastAPI->>MongoDB: Store assistant message with parsed citation tags
    FastAPI-->>Client: SSE event: citation, data: [{doc_id, page, snippet}]
```

---

## 5. Ollama Local LLM Communication

DocuMind AI communicates with Ollama over standard localhost HTTP socket (`http://localhost:11434` or custom `OLLAMA_HOST`):

- **Model:** `qwen2.5:3b-instruct`
- **Inference Mode:** Asynchronous streaming via `httpx.AsyncClient`
- **Request Parameters:**
  ```json
  {
    "model": "qwen2.5:3b",
    "prompt": "<constructed_rag_prompt>",
    "stream": true,
    "options": {
      "temperature": 0.1,
      "top_p": 0.9,
      "num_ctx": 4096,
      "num_thread": 4
    }
  }
  ```
- **Rationale for Options:**
  - `temperature: 0.1`: Minimizes speculative creativity and enforces strict groundedness.
  - `num_ctx: 4096`: Provides ample space for system instructions, 5 context chunks (~2,000 tokens), and user dialogue while remaining inside the 8GB RAM budget (KV-cache consumes ~192MB-256MB).
  - `num_thread: 4`: Maximizes CPU throughput on quad-core/octa-core consumer CPUs without freezing OS background processes.

### 5.1 Concurrency Gatekeeper & Hardware Protection (8GB RAM)
To enforce the 8GB RAM budget and prevent CPU starvation:
- The backend initializes an `asyncio.Semaphore(1)` around Ollama generation calls.
- On a quad-core CPU, running concurrent generation requests causes prompt processing and token generation speed to degrade exponentially. The semaphore queues concurrent requests, ensuring each client receives a steady stream of tokens without freezing the workstation.

---

## 6. Error Handling, Logging & Monitoring

1. **Normalized Error Response Schema:**
   Every API failure follows a predictable contract:
   ```json
   {
     "error": {
       "code": "DOCUMENT_PARSE_ERROR",
       "message": "The uploaded PDF appears corrupted or password-protected.",
       "details": {"file_name": "contract.pdf", "page_failed": 3},
       "request_id": "req_01HP8X9..."
     }
   }
   ```
2. **Graceful Degraded States:**
   - If Ollama is unreachable, API returns `503 Service Unavailable` with message `"Local AI inference service is offline. Please verify Ollama is running."`
   - If a document contains unextractable pages, processing logs warnings, parses available pages, and notes unparsed pages in `document.processing_notes`.
3. **Structured Logging:**
   - Structured JSON logs capture timestamp, log level, module name, tenant ID, request ID, duration, and token usage metrics.
