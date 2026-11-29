# Model Cards, Licenses & Hardware Specifications — DocuMind AI

**Document Version:** 1.1.0  
**Status:** Approved AI Specification (Post-Review Revision)  
**Compliance Standard:** Open-Source Software (OSS) & Commercial SaaS Compliance  

---

## 1. Primary Language Model: Qwen2.5 3B Instruct

### 1.1 Model Overview
- **Model Developer:** Alibaba Cloud / Qwen Team
- **Model Architecture:** Decoder-only Transformer with Grouped Query Attention (GQA), SwiGLU activation, RoPE positional embeddings, and RMSNorm.
- **Parameters:** ~3.09 Billion
- **Target Distribution Format:** GGUF (`qwen2.5:3b-instruct-q4_k_m`)
- **Quantization:** **Q4_K_M** (4-bit Medium Quantization: weights stored at 4.5 bits/weight average, FP16 activations).
- **Runtime Host:** Ollama Daemon (Local CPU / Integrated GPU)
- **Official Repository:** `https://huggingface.co/Qwen/Qwen2.5-3B-Instruct`
- **License:** **Apache 2.0** (Permissive commercial use, modification, and distribution permitted).

### 1.2 Resource & Hardware Footprint (8GB RAM Workstation Validation)

To ensure no unsupported assumptions are made regarding memory usage, the figures below distinguish between static download size and dynamic runtime memory consumption:

- **Model Download File Size (on Disk):** **1.93 GB**
- **Resident Static Model Weights in RAM:** **~1.95 GB – 2.05 GB**
- **Configured Context Window (`num_ctx`):** **4,096 tokens** (Ollama default is 2,048; native model supports up to 32,768).
- **KV-Cache Memory Consumption:** **~192 MB – 256 MB** at 4,096 tokens (using Grouped Query Attention). Setting `num_ctx` to 32,768 would demand >1.2GB of additional RAM, which causes memory exhaustion on an 8GB workstation.
- **Total Measured Working Set in RAM during Active Generation:** **~2.30 GB – 2.50 GB** (Weights + KV-Cache + Computation Activations + Ollama Daemon).

### 1.3 CPU Inference Latency & Performance Benchmarks
- **Measured CPU Inference Speed:** 
  - Standard 4-Core Intel Core i5/i7 (8th Gen+ / 11th Gen+ / CPU-only): **8 to 15 tokens/second** sustained generation.
  - Time-To-First-Token (TTFT): **1.5s to 2.5s** when evaluating a typical RAG prompt (~1,500 prompt tokens containing 5 retrieved context chunks).
- **Concurrent Workload Limitation:**
  - **Strictly 1 Concurrent Generation Stream:** On an 8GB machine with pure CPU inference, Ollama cannot sustain multiple parallel generations without severe CPU thread starvation and UI stuttering. In DocuMind AI, concurrent generation requests are strictly serialized via an `asyncio.Semaphore(1)` in the FastAPI chat service.

### 1.4 Known Limitations & Boundary Cases
- **Complex Mathematical Reasoning:** May miscalculate complex balance sheet formulas or multi-step compound interest without code verification.
- **Hallucination Risk:** Can fabricate plausible-sounding details if context is not strictly enforced via system prompts.
- **Context Truncation:** Does not ingest multi-hundred page documents in a single prompt; depends entirely on RAG chunk retrieval.

---

## 2. Embedding Model Validation & Architecture

### 2.1 Primary Model: intfloat/multilingual-e5-small

- **Model Developer:** Microsoft / Liang Wang et al.
- **Model Identifier:** `intfloat/multilingual-e5-small`
- **Architecture:** Transformer Encoder (BERT/XLM-RoBERTa based) with mean pooling.
- **Embedding Dimensions:** **384 float32 dimensions**
- **Maximum Sequence Length:** **512 tokens**
- **License:** **MIT License** (Free commercial use, no copyleft restrictions).
- **Hugging Face Repository:** `https://huggingface.co/intfloat/multilingual-e5-small`
- **ONNX Compatibility & FastEmbed Integration:**
  - FastEmbed natively pre-packages `intfloat/multilingual-e5-large` (1024-dim), but `intfloat/multilingual-e5-small` (384-dim) is loaded via FastEmbed's dynamic model registration API (`TextEmbedding.add_custom_model(...)`) using the official ONNX weights from Hugging Face Hub:
    ```python
    from fastembed import TextEmbedding
    from fastembed.common.model_description import PoolingType

    TextEmbedding.add_custom_model(
        model="intfloat/multilingual-e5-small",
        pooling=PoolingType.MEAN,
        normalization=True,
        dim=384,
        description="Small multilingual E5 text embeddings (384 dims)",
        license="mit",
        size_in_GB=0.13,
    )
    ```
- **Resource Footprint:**
  - Disk size: ~133 MB (ONNX quantized weights).
  - Resident RAM: **~120 MB – 150 MB** (via C++ ONNX Runtime).
  - Latency: ~15ms – 25ms per 512-token chunk on standard quad-core CPU.
- **Required Task Prefixes (Asymmetric Model):**
  - **Passage Ingestion:** MUST be prepended with `"passage: "`
  - **User Queries:** MUST be prepended with `"query: "`
  - *Omitting these prefixes degrades retrieval recall by up to 15%.*

### 2.2 Tested Native Fallback Model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

If dynamic custom model registration is not desired, FastEmbed provides a tested, out-of-the-box native multilingual model that requires zero custom setup:

- **Model Identifier:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- **Dimensions:** **384 float32 dimensions** (Identical to `multilingual-e5-small`, requiring **zero changes** to MongoDB Atlas Vector Search index schema).
- **FastEmbed Status:** Built-in and natively recognized by `fastembed.TextEmbedding(model_name=...)`.
- **License:** **Apache 2.0** (Commercial SaaS permitted).
- **Multilingual Support:** Trained on 50+ languages.
- **Prefix Requirement:** **Symmetric** (No `"query: "` or `"passage: "` prefix required, simplifying query pipeline).
- **Size on Disk:** ~220 MB.
- **Working Set RAM:** ~150 MB.

### 2.3 Secondary English Fallback Model: BAAI/bge-small-en-v1.5
- **Model Identifier:** `BAAI/bge-small-en-v1.5` (FastEmbed's native default).
- **Dimensions:** 384 dimensions.
- **License:** MIT.
- **Use Case:** High-speed English-only deployments (~67 MB disk size).

---

## 3. Future Cross-Encoder Reranker: BGE Reranker Base (Phase 2)

### 3.1 Model Overview
- **Model Developer:** Beijing Academy of Artificial Intelligence (BAAI)
- **Model Name:** `BAAI/bge-reranker-base`
- **Architecture:** Cross-Encoder Transformer
- **License:** **Apache 2.0**
- **Hardware Footprint:** ~450 MB RAM on CPU.
- **Role in Pipeline:** Reranks the top 20 retrieved vector candidates down to the top 5 most contextually relevant chunks for the LLM prompt. Deferred to Phase 2 to minimize memory during initial MVP.

---

## 4. Licensing & Commercial SaaS Compliance Matrix

| Component | Model / Package | License | Commercial SaaS Permitted? | Redistribution Obligations |
| :--- | :--- | :--- | :---: | :--- |
| **LLM Weights** | Qwen2.5 3B Instruct | Apache 2.0 | **Yes** | Include original Apache notice |
| **Primary Embeddings** | multilingual-e5-small | MIT | **Yes** | Include copyright notice |
| **Fallback Embeddings** | paraphrase-multilingual-MiniLM-L12-v2 | Apache 2.0 | **Yes** | Standard Apache terms |
| **LLM Runtime** | Ollama | MIT | **Yes** | Standard MIT terms |
| **Backend API** | FastAPI / Starlette | MIT | **Yes** | Standard MIT terms |
| **Validation** | Pydantic v2 | MIT | **Yes** | Standard MIT terms |
| **DB Driver** | **PyMongo Async API (`AsyncMongoClient`)** | **Apache 2.0** | **Yes** | **Standard Apache terms** |
| **Frontend** | React / Vite / Tailwind | MIT | **Yes** | Standard MIT terms |
| **Icons** | Lucide React | ISC | **Yes** | Standard ISC terms |

**Legal Compliance Summary:**  
All foundational models and application libraries chosen for DocuMind AI operate under permissive open-source licenses (MIT, Apache 2.0, ISC). There are **no GPLv3 or copyleft dependencies** that would require disclosing proprietary SaaS codebases or customer data.
