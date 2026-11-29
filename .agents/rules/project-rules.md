# DocuMind AI — Project Rules & Architecture Guardrails

**Scope:** Global Project Rules for Google Antigravity & Agentic Workflows  
**Single Source of Truth:** `docs/`  
**Hardware Profile:** 8GB RAM Development Machine (Intel Integrated GPU, Windows)  

---

## 1. Architecture Rules

1. **Follow Documented Architecture:** Every implementation step must adhere strictly to [Architecture.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/Architecture.md) and [Tech_stack.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/Tech_stack.md). Never invent ad-hoc data paths or architectural patterns.
2. **Locked Technology Stack:** Never alter the technology stack without documenting the rationale and obtaining explicit user approval:
   - **Backend:** FastAPI (0.115+) with Python 3.11+/3.13.
   - **Database Driver:** PyMongo Async API (`from pymongo import AsyncMongoClient`) via `pymongo>=4.9.0,<5.0.0`.
   - **No Motor:** Motor reached EOL on May 14, 2026. Never install or import `motor`.
   - **No Synchronous Client in Request Lifecycles:** Never instantiate or execute synchronous `MongoClient` within FastAPI asynchronous request lifecycles.
   - **Primary Database:** MongoDB Atlas (M0/M10+) with integrated Atlas Vector Search.
   - **Local LLM Engine:** Ollama running `qwen2.5:3b-instruct-q4_k_m`.
   - **Embedding Engine:** FastEmbed with ONNX runtime on CPU (384 dimensions).
   - **Frontend:** React + TypeScript + Vite + Tailwind CSS + Lucide Icons.
3. **Multi-Tenant Isolation:** Strictly maintain the tenant hierarchy: `Organization -> Workspace -> Documents / Conversations`. Every database query, aggregation, or vector search must inject `{ "org_id": current_user.org_id }` and, where applicable, `workspace_id`.
4. **Layered Separation of Concerns:** Maintain clean boundaries:
   - `app/api/`: Request routing, input validation, HTTP response status codes.
   - `app/services/`: Business logic, document processing, AI orchestration.
   - `app/repositories/` / `app/database/`: PyMongo `AsyncMongoClient` operations.
   - `app/models/` / `app/schemas/`: Pydantic models for validation and serialization.
   - `app/core/`: Configuration (`pydantic-settings`), logging, and security primitives.

---

## 2. Frontend Rules

1. **React with TypeScript:** Write modern React with strict TypeScript typing (`noImplicitAny`). Avoid unnecessary `any` or loose type assertions.
2. **Design System Adherence:** Follow the tokens, typography, and component specs in [Design.md](file:///d:/project/DocuMind-AI/docs/02_Design/Design.md).
3. **Responsive Layouts:** Ensure all UI views are fully functional and visually clean across mobile (<768px), tablet (768px–1024px), and desktop (>1024px).
4. **Comprehensive UI States:** Every data-fetching component must handle four distinct states:
   - **Loading:** Skeleton screens or subtle spinners.
   - **Empty:** Clear explanation and next-step action.
   - **Success:** Rendered data with responsive layouts.
   - **Error:** User-friendly error messages with retry options.
5. **Accessibility & Usability:** Maintain WCAG 2.1 AA standards, semantic HTML elements, accessible ARIA attributes, keyboard navigation, and focus management.

---

## 3. AI Engineering Rules

1. **Local LLM Inference:** Use Ollama running locally at `http://localhost:11434`. Model is strictly `qwen2.5:3b-instruct` (Q4_K_M).
2. **Context Window Constraint:** Keep context bounded at `num_ctx: 4096` to cap KV-cache memory usage (~200MB). Never expand context to 32K on 8GB machines.
3. **Single-Generation Concurrency:** Enforce `asyncio.Semaphore(1)` on backend LLM generation calls. Never permit multiple concurrent generation streams on low-memory dev setups.
4. **Deterministic Embedding Generation:** Use FastEmbed with `multilingual-e5-small` (384 dimensions) requiring `"query: "` and `"passage: "` prefixes, or native fallback `paraphrase-multilingual-MiniLM-L12-v2`. Never silently alter embedding models or change vector index dimensions.
5. **Context Grounding & Zero Hallucination:** Every document-grounded AI response must rely strictly on retrieved context enclosed in XML delimiters. If the context is insufficient, state clearly: *"I cannot find information about this in the provided documents."*
6. **Deterministic Citations:** Output source citations in the strict format `[Doc: <Document Title>, Page: <Page Number>]`. Every citation must cross-validate against retrieved chunks. Never fabricate citations or reference unretrieved pages.
7. **Centralized Model Configuration:** Keep all AI parameters (model names, temperatures, chunk sizes, token caps) in `app/core/config.py`.

---

## 4. Security Rules

1. **Zero Trust & Tenant Authorization:** Never trust client-supplied `org_id` or `workspace_id`. Always resolve the active organization and workspace from the authenticated JWT session via dependency injection.
2. **File Ingestion Security:**
   - Validate file MIME types and inspect the first 512 magic bytes (`python-magic`).
   - Enforce a strict **25.0 MB** file size ceiling.
   - Store files on disk using randomly generated UUIDs, never client-supplied filenames.
3. **Credential & Secret Protection:**
   - Load secrets (JWT secrets, Mongo URIs, API keys) exclusively from `.env` via `pydantic-settings`.
   - Never commit `.env`, private keys, certificates, or proprietary documents into Git.
4. **Password & Token Security:**
   - Hash passwords with bcrypt (work factor >= 12).
   - Sign JWT access tokens using HS256 with configured expiration (default: 60 minutes).
5. **Indirect Prompt Injection Defense:** Treat all extracted document text as untrusted data. Enclose context within `<context>` and `<document>` XML delimiters and enforce strict system instructions prohibiting prompt overrides.

---

## 5. Coding & Quality Rules

1. **Clean & Modular Code:** Write small, single-responsibility functions with descriptive naming. Avoid monolithic files and duplicate logic.
2. **Strict Python Typing:** Include type annotations on all function arguments, return values, and class attributes.
3. **Pydantic Validation:** Use Pydantic v2 schemas for all incoming HTTP request bodies, query parameters, and outgoing JSON responses.
4. **Pure Asynchronous I/O:** Use `async`/`await` for all network calls, database queries, and file streaming. Do not block the event loop.
5. **Robust Exception Handling:** Catch specific exceptions and return appropriate HTTP status codes (e.g., 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 422 Unprocessable Entity). Never silently swallow exceptions.
6. **No Unnecessary Dependencies:** Evaluate every new package against the 8GB RAM budget and maintenance overhead. Avoid PyTorch, Transformers, or bloated heavy libraries.
7. **Scoped Changes:** Implement only the approved task scope. Avoid unsolicited refactoring of unrelated modules.

---

## 6. Standard Development Workflow

For every implementation task:

1. **Inspect:** Examine existing code, dependencies, and relevant specifications in `docs/`.
2. **Plan:** Present an implementation plan outlining target files, architecture considerations, and potential risks before writing code.
3. **Execute:** Implement strictly within the approved task scope following coding conventions.
4. **Test:** Write and execute automated unit, integration, or API tests.
5. **Verify:** Check test results, verify 8GB RAM resource footprint, and review diffs.
6. **Report Evidence:** Present actual test outputs, modified files, and remaining limitations.
7. **Sync Docs:** Update [Tasks.md](file:///d:/project/DocuMind-AI/docs/04_Development/Tasks.md) to `COMPLETED` and update [CHANGELOG.md](file:///d:/project/DocuMind-AI/CHANGELOG.md) when features are verified.

> [!IMPORTANT]
> Never claim a test passed or an integration succeeded without actually running the command and inspecting the output.
