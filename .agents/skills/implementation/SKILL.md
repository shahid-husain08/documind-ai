---
name: implementation
description: >-
  Guides the end-to-end implementation of new DocuMind AI features, endpoints, services, and UI components according to the approved architecture and task roadmap. Use when starting or executing any approved task from Tasks.md.
---

# Feature Implementation Runbook — DocuMind AI

This skill guides the disciplined implementation of backend services, API endpoints, data models, and frontend UI components for the DocuMind AI platform.

---

## 1. Pre-Implementation Phase

Before writing or modifying any code:

1. **Verify Task Authorization:**
   - Locate the target task ID in [Tasks.md](file:///d:/project/DocuMind-AI/docs/04_Development/Tasks.md).
   - Verify that all prerequisite tasks are marked `COMPLETED`.
   - Read the corresponding acceptance criteria in [Acceptance_criteria.md](file:///d:/project/DocuMind-AI/docs/01_Product/Acceptance_criteria.md).

2. **Inspect Target Specifications:**
   - Review relevant architectural diagrams and API specs in [Architecture.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/Architecture.md) and [API_documentation.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/API_documentation.md).
   - Inspect database models and indexes in [database_schema.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/database_schema.md).
   - If UI work, review component tokens and wireframes in [Design.md](file:///d:/project/DocuMind-AI/docs/02_Design/Design.md).

3. **Formulate & Present Implementation Plan:**
   Before making edits, present a concise plan to the user:
   - **Target Scope:** Explicit Task ID and user story.
   - **Files Expected to Change:** Exact file paths to create or modify.
   - **Architecture Considerations:** How tenant isolation (`org_id`), async I/O, and data flow are maintained.
   - **Potential Risks & Edge Cases:** Validation traps, concurrency bottlenecks, or memory constraints.

---

## 2. Implementation Execution Guidelines

1. **Strict Scope Control:**
   - Implement **only** the approved task scope. Do not combine multiple roadmap tasks or refactor unrelated code.
2. **Backend Implementation Conventions:**
   - Framework: FastAPI with Python type annotations.
   - Database Driver: Use PyMongo Async API (`from pymongo import AsyncMongoClient`).
   - Repository Pattern: Wrap database queries in repository/data-access layers.
   - Dependency Injection: Inject database clients and user authentication contexts via FastAPI `Depends()`.
   - Async Safety: All database operations and I/O must be awaited. Never use synchronous blocking calls.
   - Schema Validation: Define strict Pydantic v2 schemas for all request payloads and responses.
3. **Frontend Implementation Conventions:**
   - Framework: React with TypeScript and Vite.
   - Styling: Tailwind CSS classes matching the color tokens in [Design.md](file:///d:/project/DocuMind-AI/docs/02_Design/Design.md).
   - State Handling: Implement loading, empty, success, and error states for all asynchronous operations.
   - Responsiveness: Test layout responsiveness across mobile, tablet, and desktop breakpoints.
4. **Hardware Budget Enforcement:**
   - Ensure backend processes remain within the 8GB RAM host machine budget (< 3.5GB combined RAM).
   - Cap context windows at 4096 tokens. Enforce `asyncio.Semaphore(1)` for LLM generation tasks.

---

## 3. Post-Implementation Verification & Testing

Every implementation must be verified with concrete evidence:

1. **For Backend Tasks:**
   - Add unit tests in `backend/tests/unit/` or integration tests in `backend/tests/integration/`.
   - Run tests via pytest inside the virtual environment:
     ```powershell
     .\backend\venv\Scripts\python -m pytest backend/tests/ -v
     ```
   - Verify validation errors (e.g., HTTP 422 for malformed payloads, 401 for missing tokens, 403 for cross-tenant access).
   - Verify that `AsyncMongoClient` connects and closes cleanly without leaking sockets.

2. **For Frontend Tasks:**
   - Run the development server and verify that build and bundling succeed:
     ```powershell
     npm run build
     ```
   - Check for clean TypeScript compilation (`tsc --noEmit`).
   - Check browser console for errors or unhandled promise rejections.
   - Verify responsive rendering and keyboard navigation.

---

## 4. Documentation Synchronization & Completion Checklist

Before concluding the implementation turn:

- [ ] All newly created or modified files pass static checks.
- [ ] Automated tests were executed and passed (with actual test output provided).
- [ ] No secrets, credentials, or generated files are tracked by Git.
- [ ] [Tasks.md](file:///d:/project/DocuMind-AI/docs/04_Development/Tasks.md) status updated from `PENDING` or `IN_PROGRESS` to `COMPLETED`.
- [ ] [CHANGELOG.md](file:///d:/project/DocuMind-AI/CHANGELOG.md) updated under the current version release notes.
- [ ] Implementation report delivered with:
  - List of created/modified files.
  - Summary of key architectural changes.
  - Actual test execution logs.
  - Remaining issues or dependencies for subsequent tasks.
