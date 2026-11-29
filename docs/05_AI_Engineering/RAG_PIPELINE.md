# RAG Pipeline Engineering Specification — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved for Implementation  
**Classification:** Core AI Engineering  
**Primary Models:** `Qwen2.5 3B Instruct` (Ollama) & `intfloat/multilingual-e5-small` (384 dimensions)  

---

## 1. End-to-End 16-Step RAG Lifecycle

DocuMind AI implements a deterministic, multi-tenant Retrieval-Augmented Generation pipeline. The complete workflow spans sixteen sequential stages:

```mermaid
flowchart TD
    subgraph IngestionLifecycle["Ingestion Phase (Offline / Asynchronous)"]
        S1["1. Document Upload"] --> S2["2. File Validation"]
        S2 --> S3["3. Text Extraction"]
        S3 --> S4["4. OCR (Fallback if scanned)"]
        S4 --> S5["5. Text Preprocessing & Cleaning"]
        S5 --> S6["6. Semantic Chunking (512 tokens)"]
        S6 --> S7["7. Dense Embedding Generation"]
        S7 --> S8["8. Vector Storage (MongoDB Atlas)"]
    end

    subgraph QueryLifecycle["Query & Generation Phase (Online / Real-time)"]
        S9["9. Query Ingestion & Validation"] --> S10["10. Query Embedding Generation"]
        S10 --> S11["11. Metadata Scoped Vector Retrieval"]
        S11 --> S12["12. Optional Neural Reranking"]
        S12 --> S13["13. Context Assembly & Guardrails"]
        S13 --> S14["14. LLM Generation via Ollama"]
        S14 --> S15["15. Deterministic Citation Parsing"]
        S15 --> S16["16. SSE Response Streaming to Client"]
    end

    S8 -.-> S11
```

---

## 2. Detailed Technical Stage Specifications

### Stage 1: Document Upload
- Client sends file binary via `multipart/form-data` to `/api/v1/workspaces/{id}/documents`.
- Temporary storage on local disk buffer.

### Stage 2: File & Security Validation
- **MIME & Magic Bytes Check:** Inspects first 512 bytes with `python-magic` to guarantee file headers match MIME types (`application/pdf`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `text/plain`).
- **File Size Verification:** Hard limit of **25.0 MB** to avoid memory spikes on 8GB host machines.
- **SHA-256 Hash Computation:** Prevents duplicate ingestion within the same workspace.

### Stage 3: Text Extraction
- **PDF Extraction:** Handled via `pypdf` (fast native text stream) and `pdfplumber` (table and bounding box fallback).
- **DOCX Extraction:** Handled via `python-docx` iterating over paragraphs, headings, and tables.
- **TXT Extraction:** Handled with automatic encoding detection (`chardet`).
- **Page Marker Preservation:** Physical page boundaries are tracked throughout parsing:
  ```python
  ExtractedPage(page_number=1, text="...", tables=[...])
  ```

### Stage 4: OCR (Fallback for Scanned Documents - Phase 2)
- If extracted text across all pages yields fewer than 50 characters, the document is flagged as a scanned image.
- Tesseract OCR (`pytesseract`) converts pages to grayscale images (300 DPI) and extracts optical text.

### Stage 5: Text Preprocessing & Normalization
- Strip non-printable ASCII control characters.
- Normalize excessive whitespace, carriage returns, and tabs while preserving paragraph breaks (`\n\n`).
- Clean table formatting into structured Markdown tables for optimal LLM comprehension.

### Stage 6: Semantic Chunking Strategy
- **Algorithm:** Recursive Character Splitting with Markdown and structure awareness.
- **Hierarchy of Separators:** `["\n\n# ", "\n\n## ", "\n\n", "\n", ". ", " ", ""]`
- **Target Chunk Size:** **512 tokens (~1,500 characters)**.
- **Chunk Overlap:** **100 tokens (~300 characters)**. Overlap guarantees that entities, pronouns, and clauses crossing chunk boundaries are not lost.
- **Header Injection:** Each chunk is prepended with parent metadata:
  ```
  [Document: Annual_Report_2024.pdf | Page: 4 | Section: Financial Highlights]
  <chunk_body_text>
  ```

### Stage 7: Local Embedding Generation
- **Primary Model:** `intfloat/multilingual-e5-small` (registered in FastEmbed via custom ONNX definition).
- **Tested Native Fallback:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (FastEmbed built-in native model).
- **Dimensionality:** Exactly **384 float32 dimensions** across both models (matching MongoDB Atlas Vector Search index schema).
- **Asymmetric Prefix Rule (for e5-small):**
  - Ingestion passages MUST be prepended with: `"passage: "`
  - Example: `"passage: [Document: Annual_Report...] Net operating income..."`
  - *(Note: The fallback `paraphrase-multilingual-MiniLM-L12-v2` is symmetric and does not require prefixes).*
- **Normalization:** Vectors are L2-normalized so that inner product equals cosine similarity.
- **Inference Runtime:** `fastembed` using ONNX Runtime for CPU execution, keeping resident RAM footprint under 160MB without importing PyTorch.

### Stage 8: Vector Storage in MongoDB Atlas
- Chunks are inserted in batches of 50 into the `document_chunks` collection.
- Documents include mandatory tenant filtering tags: `{ "org_id": ..., "workspace_id": ..., "document_id": ... }`.

### Stage 9: Query Ingestion & Validation
- User query is sanitized to prevent prompt delimiter breakout.
- Token count capped at 256 tokens for query input.

### Stage 10: Query Embedding Generation
- Query text MUST be prepended with: `"query: "`
- Example: `"query: What was the company's net operating income?"`
- Embedded into a 384-dimensional dense vector.

### Stage 11: Scoped Vector Retrieval ($vectorSearch)
- Query sent to MongoDB Atlas Vector Search using the `vector_index_chunks` index.
- Cosine similarity metric.
- `numCandidates: 50`, `limit: 5` (retrieves top 5 chunks).
- Enforces strict tenant isolation pre-filter (`org_id` and `workspace_id`).

### Stage 12: Neural Reranking (Phase 2 Enhancement)
- Cross-encoder reranker (`BAAI/bge-reranker-base`) scores pairs of `(query, passage)` to re-sort candidates before context construction.
- *Note:* In MVP on 8GB machines, reranking is bypassed to preserve CPU and RAM; Atlas vector cosine score is used directly.

### Stage 13: Context Construction & System Prompting
- Top chunks are packaged inside XML delimiters `<context>...</context>`.
- **System Prompt:**
  ```text
  You are DocuMind AI, an enterprise document intelligence assistant.
  Your task is to answer the user's question using ONLY the facts provided in the context below.

  GUIDELINES:
  1. Base every statement directly on the provided context.
  2. If the context does not contain enough information to answer the question, state:
     "The uploaded documents do not contain sufficient information to answer this question."
  3. Never speculate, assume, or invent facts not present in the text.
  4. When referencing a fact, cite the document and page number using this exact format:
     [Doc: <doc_id>, Page: <page_number>]

  <context>
  {retrieved_chunks_with_metadata}
  </context>
  ```

### Stage 14: LLM Generation via Ollama
- FastAPI sends an asynchronous HTTP POST request to Ollama daemon (`http://localhost:11434/api/generate`).
- Model: `qwen2.5:3b-instruct` (Q4_K_M GGUF format, 1.93 GB on disk, ~2.30 GB – 2.50 GB resident RAM).
- Parameters: `temperature: 0.1`, `num_ctx: 4096`, `num_thread: 4`, `stream: true`.
- **Workload Concurrency Guard:** Wrapped in `asyncio.Semaphore(1)` to guarantee strictly 1 active LLM generation on the 8GB CPU workstation, avoiding CPU thread thrashing and memory paging. Sustained CPU throughput: ~8–15 tokens/second.

### Stage 15: Citation Extraction & Validation
- As tokens stream from the LLM, the backend identifies citation pattern regex: `\[Doc:\s*(\w+),\s*Page:\s*(\d+)\]`.
- Extracted references are cross-checked against the retrieved chunks to ensure the model cited an actual chunk present in the prompt.
- Validated citation payloads are packaged with chunk IDs and snippet excerpts.

### Stage 16: Response Delivery & Client Rendering
- Tokens stream to the browser via Server-Sent Events (SSE).
- The client UI renders live text while rendering verified citations as clickable badge pills.

---

## 3. Communication Between FastAPI and Ollama

```mermaid
sequenceDiagram
    autonumber
    participant App as FastAPI Backend (httpx.AsyncClient)
    participant Ollama as Ollama Daemon (localhost:11434)
    participant Model as Qwen2.5 3B Engine (CPU)

    App->>Ollama: POST /api/generate {model: "qwen2.5:3b", prompt: "...", stream: true}
    Note over Ollama,Model: Ollama loads GGUF weights into CPU RAM
    loop Stream Output
        Model-->>Ollama: Generate next token
        Ollama-->>App: HTTP chunk: {"response": "token", "done": false}
        App-->>App: Forward SSE token to browser
    end
    Model-->>Ollama: EOS Token reached
    Ollama-->>App: Final chunk: {"done": true, "eval_count": 142, "eval_duration": ...}
```

---

## 4. Grounding & Hallucination Mitigation Rules

> [!CAUTION]
> AI models, including Qwen2.5 3B, are probabilistic token generators and are **never guaranteed to be 100% accurate**. The system is engineered to minimize hallucinations, but users must always verify critical claims using the provided source citations.

### Hallucination Defenses
1. **Low Temperature (0.1):** Prevents creative token sampling.
2. **Explicit Negative Constraint:** The model is explicitly forbidden from using external parametric knowledge if the context is empty or irrelevant.
3. **Citation Cross-Validation:** Any citation emitted by the model that does not correspond to a chunk present in the retrieved context is flagged or stripped before display.
