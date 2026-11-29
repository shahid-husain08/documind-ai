---
name: rag-engineering
description: >-
  Guides the development, optimization, and evaluation of the DocuMind AI document intelligence and RAG pipeline. Use when working on document parsing, chunking, embeddings, vector indexing, retrieval, Ollama generation, citations, or RAG evaluation.
---

# RAG Engineering & AI Quality Runbook — DocuMind AI

This skill enforces the 16-step Retrieval-Augmented Generation pipeline documented in [RAG_PIPELINE.md](file:///d:/project/DocuMind-AI/docs/05_AI_Engineering/RAG_PIPELINE.md) and the evaluation benchmarks in [AI_EVALUATION.md](file:///d:/project/DocuMind-AI/docs/05_AI_Engineering/AI_EVALUATION.md).

---

## 1. Pipeline Stages & Architectural Constraints

When developing or modifying any stage of the RAG lifecycle, observe these non-negotiable rules:

### Stage 1–3: Document Ingestion & Text Extraction
- Support formats: PDF (`pypdf`, `pdfplumber`), DOCX (`python-docx`), and plain text (`txt`).
- Track physical page boundaries: Every extracted page must retain `page_number` (1-indexed).
- Extract structured tables cleanly to prevent markdown format degradation.

### Stage 4–6: Text Cleaning & Chunking
- Strip non-printable ASCII control characters, null bytes, and malicious escape codes.
- Use **Recursive Character Chunking** targeting ~512 tokens (~1,800–2,000 characters) with a 100-token overlap.
- Inject parent context headers into every chunk:
  ```text
  [Document: Annual_Report_2025.pdf | Page: 4 | Section: 2.1 Financial Highlights]
  <chunk text>
  ```

### Stage 7–8: Dense Embeddings & Vector Storage
- **Primary Model:** `intfloat/multilingual-e5-small` (384 dimensions, MIT license).
  - Prefix rule: Queries **MUST** prepend `"query: "`. Ingested document chunks **MUST** prepend `"passage: "`.
- **Native Fallback Model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions, Apache 2.0 license, symmetric prefix).
- **Runtime:** `fastembed` with ONNX Runtime running on CPU. Never install PyTorch in backend web processes.
- **Atlas Vector Search Index:** `vector_index_chunks` on collection `document_chunks`.
  - Dimensions: 384
  - Metric: `cosine`
  - Indexed filter paths: `org_id` and `workspace_id`

### Stage 9–11: Scoped Retrieval & Pre-Filtering
- Always execute `$vectorSearch` with strict tenant pre-filtering:
  ```json
  {
    "$vectorSearch": {
      "index": "vector_index_chunks",
      "path": "embedding",
      "queryVector": [...],
      "numCandidates": 50,
      "limit": 5,
      "filter": {
        "org_id": { "$eq": current_org_id },
        "workspace_id": { "$eq": current_workspace_id }
      }
    }
  }
  ```
- Retrieval latency target: P95 < 350ms.

### Stage 12–14: Context Assembly & LLM Generation
- Enclose retrieved chunks in explicit XML delimiters to prevent prompt injection:
  ```xml
  <context>
    <document id="doc_1" title="Contract.pdf" page="3">
      ...chunk text...
    </document>
  </context>
  ```
- **Local LLM Engine:** Ollama running `qwen2.5:3b-instruct` (Q4_K_M).
- **Concurrency Guard:** Enforce `asyncio.Semaphore(1)` on generation requests.
- **Context Cap:** Explicitly lock `num_ctx: 4096`.
- **Anti-Hallucination Directive:** If context does not contain the answer, the LLM must reply: *"I cannot find information about this in the provided documents."*

### Stage 15–16: Deterministic Citations & Streaming
- LLM outputs citations in the exact format: `[Doc: <Document Title>, Page: <Page Number>]`.
- Backend post-processes citations, validates them against retrieved chunks, and emits structured SSE citation events to the client.

---

## 2. Evaluation Framework (Separate Retrieval & Generation)

Always evaluate the retrieval pipeline separately from the generation pipeline.

### 2.1 Retrieval Evaluation Metrics
| Metric | MVP Target | Production Target | How to Measure |
| :--- | :---: | :---: | :--- |
| **HitRate@5** | >= 85% | >= 95% | Fraction of evaluation queries where at least 1 ground-truth chunk is in top 5 retrieved. |
| **MRR** | >= 0.70 | >= 0.85 | Mean reciprocal rank ($1/\text{rank}$) of first relevant chunk. |
| **P95 Latency**| < 350 ms | < 200 ms | Elapsed time for MongoDB Atlas vector aggregation. |

### 2.2 Generation Evaluation Metrics (RAG Triad)
| Metric | MVP Target | Description |
| :--- | :---: | :--- |
| **Groundedness / Faithfulness** | **100%** | Zero fabricated facts. All claims verifiable against retrieved context. |
| **Context Relevance** | >= 75% | Ratio of retrieved context directly useful for answering the query. |
| **Answer Relevance** | >= 85% | Direct semantic alignment between the user's question and the generated answer. |

---

## 3. RAG Verification Runbook

When verifying or benchmarking the RAG pipeline:

1. **Verify Vector Dimension Consistency:**
   ```powershell
   .\backend\venv\Scripts\python -c "from fastembed import TextEmbedding; model = TextEmbedding('BAAI/bge-small-en-v1.5'); print('Dim:', len(next(model.embed(['test']))))"
   ```
2. **Verify Ollama Availability & Model:**
   ```powershell
   ollama list
   ollama run qwen2.5:3b "Respond with: RAG Pipeline Operational"
   ```
3. **Execute AI Evaluation Benchmark:**
   ```powershell
   .\backend\venv\Scripts\python backend/tests/ai_eval/run_ai_eval.py
   ```
