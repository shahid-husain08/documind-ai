# AI Evaluation Framework & Quality Benchmarks — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved Specification  
**Framework:** RAG Triad (Context Relevance, Groundedness, Answer Relevance) + Retrieval Metrics  

---

## 1. Evaluation Methodology & Core Metrics

To verify that DocuMind AI functions reliably as an enterprise platform, the AI subsystem must be continuously evaluated across two distinct sub-pipelines:
1. **Retrieval Pipeline Evaluation:** Did the vector search find the right chunks?
2. **Generation Pipeline Evaluation:** Did the LLM synthesize a truthful, grounded, and relevant answer?

```mermaid
flowchart LR
    subgraph RetrievalEval["1. Retrieval Evaluation"]
        Query["User Query"] --> Retriever["$vectorSearch"]
        Retriever --> Chunks["Retrieved Chunks"]
        Chunks --> M1["Context Relevance\n(HitRate@K, MRR)"]
    end

    subgraph GenerationEval["2. Generation Evaluation (RAG Triad)"]
        Chunks --> Prompt["Constructed Prompt"]
        Prompt --> LLM["Qwen2.5 3B (Ollama)"]
        LLM --> Response["Generated Answer"]
        
        Chunks -.-> M2["Groundedness / Faithfulness\n(Zero Hallucination)"]
        Response -.-> M2
        Query -.-> M3["Answer Relevance\n(Direct Intent Match)"]
        Response -.-> M3
    end
```

---

## 2. Retrieval Evaluation Metrics

| Metric | Target (MVP) | Target (Production) | Description / Calculation |
| :--- | :---: | :---: | :--- |
| **Hit Rate @ 5** | >= 85% | >= 95% | Fraction of test queries where at least one ground-truth context chunk is present in the top 5 retrieved candidates. |
| **Mean Reciprocal Rank (MRR)** | >= 0.70 | >= 0.85 | Average of reciprocal ranks ($1/\text{rank}$) of the first relevant chunk across all evaluation queries. |
| **Vector Search Latency (P95)** | < 350 ms | < 200 ms | Time elapsed for MongoDB Atlas to execute `$vectorSearch` with tenant pre-filtering. |

---

## 3. Generation Evaluation: The RAG Triad

DocuMind AI evaluates generative output along the three standard axes of the **RAG Triad**:

### 3.1 Groundedness / Faithfulness (Anti-Hallucination)
- **Definition:** The percentage of claims made in the generated answer that can be directly verified against the provided source chunks.
- **Pass Criterion:** **100%**. An answer with even one fabricated fact (e.g., claiming a revenue of \$50M when the text says \$40M) is scored as an immediate failure.
- **Formula:**
  $$\text{Faithfulness} = \frac{\text{Number of verifiable statements in response}}{\text{Total statements in response}}$$

### 3.2 Context Relevance
- **Definition:** The proportion of retrieved context that is directly useful in answering the user query.
- **Pass Criterion:** >= 75%. Measures whether the retriever is delivering clean signal or cluttering the 4,096-token context window with irrelevant noise.

### 3.3 Answer Relevance
- **Definition:** The degree to which the generated response directly addresses the specific user inquiry without evading or providing superfluous non-sequiturs.
- **Pass Criterion:** >= 90%.

### 3.4 Citation Precision
- **Definition:** The proportion of inline citations (`[Doc: X, Page: Y]`) that point to the exact physical page and chunk containing the claimed evidence.
- **Pass Criterion:** **100%**. False or invalid citation tags are classified as critical bugs.

---

## 4. Hardware & Latency Benchmarks (8GB RAM / CPU Target)

| Metric | Threshold (MVP) | Critical Alert Level | Measurement Condition |
| :--- | :---: | :---: | :--- |
| **Time-to-First-Token (TTFT)** | **1.5 s – 2.5 s** | > 4.0 s | Warm evaluation of ~1,500 prompt tokens on 4-core Intel CPU |
| **Generation Throughput** | **8 – 15 tokens/s** | < 5 tokens/s | Sustained CPU inference on `qwen2.5:3b` Q4_K_M |
| **Embedding Latency (Batch 32)** | <= 2.5 s | > 5.0 s | Ingestion of 32 chunks via `fastembed` ONNX Runtime |
| **Ollama Resident RAM** | **<= 2.50 GB** | > 2.80 GB | Peak generation memory (1.95GB weights + ~200MB KV-cache at `num_ctx: 4096` + buffers) |
| **Active LLM Concurrency** | **Strictly 1** | > 1 concurrent | Enforced via `asyncio.Semaphore(1)` to prevent CPU thrashing |
| **Total Host Memory Headroom** | >= 1.0 GB Free | < 500 MB Free | Total unallocated system RAM during active RAG session |

---

## 5. Automated Evaluation Suite Architecture

During testing (see `TESTING_STRATEGY.md`), DocuMind AI runs a deterministic automated evaluation script:

```
backend/tests/ai_eval/
├── datasets/
│   ├── sample_contracts_golden.json   # 50 verified query-answer-chunk triplets
│   └── financial_reports_golden.json  # 50 verified query-answer-chunk triplets
├── evaluators/
│   ├── test_retrieval_mrr.py          # Calculates HitRate and MRR
│   ├── test_faithfulness.py           # Asserts zero hallucinated claims
│   └── test_citation_integrity.py     # Asserts all cited pages match source chunks
└── run_ai_eval.py                     # CLI benchmark runner with markdown report export
```

### 5.1 Sample Golden Dataset Item Schema
```json
{
  "test_id": "eval_fin_014",
  "document_filename": "Annual_Report_2024.pdf",
  "query": "What was the operating cash flow in 2024?",
  "ground_truth_chunks": [
    {
      "page_number": 18,
      "expected_keyword": "$412.3 million"
    }
  ],
  "expected_answer_keywords": ["412.3 million", "operating activities"],
  "refusal_expected": false
}
```

---

## 6. Disclaimers & Operational Reality

1. **Probabilistic Outputs:** Generative language models do not have internal understanding; they calculate conditional probabilities over vocabulary tokens.
2. **Deterministic Mitigations:** The platform's sole path to reliability is strict retrieval scoping, low temperature sampling (`0.1`), explicit negative constraints, and interactive clickable citations that empower human-in-the-loop verification.
3. **Continuous Re-benchmarking:** Any change to chunk size (e.g. from 512 to 256), overlap, or system prompt must re-run `run_ai_eval.py` to confirm that Hit Rate and Faithfulness do not regress.
