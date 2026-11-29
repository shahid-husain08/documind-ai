---
name: debugging
description: >-
  Provides a disciplined, root-cause-driven debugging runbook for diagnosing and fixing bugs and runtime errors in DocuMind AI without introducing regressions. Use when investigating errors, broken tests, unexpected behavior, or memory pressure.
---

# Systematic Debugging Runbook — DocuMind AI

This skill defines a disciplined, 9-step root-cause debugging methodology for investigating test failures, runtime exceptions, memory spikes, and unexpected behavior in DocuMind AI.

> [!CAUTION]
> **No Speculative Modifications:** Never randomly modify multiple files in the hope that an error disappears. Always isolate the root cause before applying the smallest safe fix.

---

## 1. Nine-Step Root-Cause Debugging Methodology

### Step 1: Reproduce the Error Reliably
- Formulate a minimal, deterministic reproduction script or command:
  ```powershell
  # Example: Run specific failing test with verbose output and stack trace
  .\backend\venv\Scripts\python -m pytest backend/tests/unit/test_parsers.py -k "test_pdf_page_extraction" -vv --tb=long
  ```
- Do not attempt fixes until the failure has been observed in a reproducible manner.

### Step 2: Capture the Exact Error Message & Stack Trace
- Extract the full traceback, error classification, and failure location.
- Record the exact line numbers and variables involved.

### Step 3: Identify the Failing Module & Call Path
- Trace the execution path through the system:
  `Client Request -> API Router -> Middleware -> Service -> Repository -> External Dependency`
- Pinpoint whether the error is:
  - Input validation failure (Pydantic / FastAPI 422).
  - Business logic bug (chunking, parsing, citation regex).
  - Async lifecycle issue (unawaited coroutine, event loop conflict).
  - External integration failure (Ollama offline, Atlas network timeout).
  - Hardware constraint violation (OOM, memory exhaustion).

### Step 4: Trace the Root Cause
- Ask *why* the failure occurred at that specific point.
- Check data invariants:
  - Did an unexpected `None` or empty dictionary reach a parser?
  - Was a collection queried without `{ "org_id": ... }`?
  - Did Ollama return an empty response or malformed citation tag?

### Step 5: Check Related Dependencies & Environment State
- Verify virtual environment health and package versions:
  ```powershell
  .\backend\venv\Scripts\python -m pip list | Select-String -Pattern "fastapi|pymongo|fastembed|pydantic"
  ```
- Check daemon availability:
  - Is Ollama active at `http://localhost:11434`?
  - Is memory consumption exceeding 8GB RAM bounds?
    ```powershell
    Get-Process python, ollama_app -ErrorAction SilentlyContinue | Select-Object ProcessName, Id, @{Name="RAM_MB"; Expression={[math]::round($_.WorkingSet64 / 1MB, 2)}}
    ```

### Step 6: Propose the Smallest Safe Fix
- Formulate the minimal necessary change that resolves the root cause without altering public API contracts or touching unrelated modules.
- Present the planned fix and rationale before modifying files.

### Step 7: Implement the Fix
- Apply the targeted fix cleanly following project conventions (type annotations, async safety, error handling).

### Step 8: Run Regression Tests
- Re-run the reproducing test command to confirm resolution.
- Run the full test suite to ensure no regressions were introduced:
  ```powershell
  .\backend\venv\Scripts\python -m pytest backend/tests/ -v
  ```

### Step 9: Document the Resolution & Root Cause
- Record the root cause, affected files, fix details, and lessons learned.
- If the bug was caused by an architectural tradeoff or dependency subtlety, log an entry in [DECISIONS.md](file:///d:/project/DocuMind-AI/docs/04_Development/DECISIONS.md) or update the relevant test suite.

---

## 2. Common DocuMind AI Failure Modes & Diagnostics

| Symptom | Probable Cause | Diagnostic Command / Check | Remediation |
| :--- | :--- | :--- | :--- |
| `RuntimeError: Task attached to a different loop` | MongoClient shared across threads or event loops | Check PyMongo initialization in `backend/app/database/` | Use single `AsyncMongoClient` initialized inside FastAPI lifespan context. |
| `ServerSelectionTimeoutError` | MongoDB Atlas cluster unreachable or `.env` URI missing | Check `MONGODB_URI` in `.env` | Configure valid Atlas connection string or handle offline development mode gracefully. |
| `httpx.ConnectError: [WinError 10061]` | Ollama daemon not running on port 11434 | Run `Get-Process ollama*` in PowerShell | Start Ollama service or execute `ollama serve`. |
| `CUDA out of memory` / Host OOM freeze | Context window too large or parallel generation | Check `num_ctx` in generation payload | Enforce `num_ctx: 4096` and `asyncio.Semaphore(1)`. |
| Empty vector search results | Missing query prefix or mismatched vector dimension | Inspect `queryVector` length and prefix | Use `"query: "` prefix for `multilingual-e5-small` and verify 384 dimensions. |
