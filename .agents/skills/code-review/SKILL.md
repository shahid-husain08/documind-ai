---
name: code-review
description: >-
  Performs rigorous, non-destructive code reviews of DocuMind AI implementations, verifying logical correctness, security, tenant isolation, async patterns, and test coverage. Use when asked to review, audit, or inspect code before merging or committing.
---

# Code Review Runbook — DocuMind AI

This skill provides a comprehensive 10-point inspection protocol for reviewing pull requests, newly authored modules, and refactored code within the DocuMind AI repository.

> [!IMPORTANT]
> **Non-Destructive Principle:** Do not modify code files during a code review unless explicitly requested by the user. Conduct the review, catalog all observations, and report structured findings.

---

## 1. Ten-Point Review Checklist

Every code review must systematically inspect the following ten dimensions:

### 1. Logical Correctness & Edge Cases
- Does the code fulfill the functional requirements defined in [Acceptance_criteria.md](file:///d:/project/DocuMind-AI/docs/01_Product/Acceptance_criteria.md)?
- Are off-by-one errors present in chunking, pagination, or token counting?
- Are `None`, `null`, empty string, and empty list inputs handled safely?

### 2. Security Vulnerabilities
- Are untrusted inputs sanitized before parsing or rendering?
- Are file uploads validated for magic bytes, MIME types, and 25MB size limits?
- Are paths constructed using secure utilities (`os.path.basename` / `pathlib.Path`) to prevent directory traversal?
- Are JWT secrets, database connection strings, or sensitive tokens hardcoded?

### 3. Multi-Tenant Isolation
- Does every MongoDB query, update, aggregation, and vector search filter by `org_id`?
- Is `workspace_id` validated against the user's active organization membership?
- Are cross-tenant data leaks possible through shared cache keys or unauthenticated endpoints?

### 4. Asynchronous Programming Correctness
- Are all coroutines properly awaited?
- Are there unawaited async functions or coroutines passed where regular values are expected?
- Is there any legacy `motor` import (`import motor`, `motor.motor_asyncio`)?
- Is a synchronous `MongoClient` instantiated or called within an async FastAPI route handler?

### 5. Database Query Correctness & Index Efficiency
- Are queries aligned with the compound indexes defined in [database_schema.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/database_schema.md)?
- Do updates use safe atomic operators (`$set`, `$inc`, `$push`) rather than full document overwrites?
- Are database connections acquired and released cleanly via the FastAPI lifespan / dependency injection?

### 6. Error Handling & Exception Safety
- Are specific exceptions caught rather than bare `except:` or `except Exception:`?
- Are exceptions logged with contextual information (without leaking sensitive PII or credentials)?
- Are clear, user-safe HTTP status codes returned (400, 401, 403, 404, 422)?
- Does the application fail gracefully during external service outages (Ollama down, Atlas timeout)?

### 7. Performance & Memory Budget (8GB RAM Compliance)
- Does the code respect the 8GB RAM host machine budget?
- Is `asyncio.Semaphore(1)` used to gate concurrent Ollama LLM generation calls?
- Is Ollama context strictly capped at `num_ctx: 4096`?
- Are files and large responses streamed rather than buffered entirely into memory?
- Are heavy dependencies (e.g., PyTorch, Transformers) introduced unnecessarily?

### 8. Code Quality, Modularization & Typing
- Does Python code have full type annotations (`mypy` compliant)?
- Does TypeScript code avoid unnecessary `any` or loose type casting?
- Are single-responsibility principles maintained (controllers vs. services vs. repositories)?
- Are constants, prompt templates, and magic numbers centralized in configuration?

### 9. Test Coverage & Quality
- Are there accompanying unit or integration tests for all new behaviors?
- Do the tests cover error cases, edge cases, and boundary conditions, not just the happy path?
- Do integration tests assert multi-tenant isolation (confirming 403 when User A accesses Tenant B)?

### 10. Documentation Synchronization
- Have API route changes been reflected in [API_documentation.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/API_documentation.md)?
- Have schema changes been reflected in [database_schema.md](file:///d:/project/DocuMind-AI/docs/03_Architecture/database_schema.md)?
- Has architectural rationale been recorded in [DECISIONS.md](file:///d:/project/DocuMind-AI/docs/04_Development/DECISIONS.md)?

---

## 2. Findings Severity Classification

Catalog all findings under one of four severity tiers:

| Severity | Definition | Action Required |
| :--- | :--- | :--- |
| **CRITICAL** | Security flaw, cross-tenant data leak, EOL driver usage (Motor), sync blocking in async loop, or severe memory leak causing host OOM. | Must be fixed immediately. Blocks merge. |
| **HIGH** | Functional bug, unhandled exception in core flow, missing tenant index, or missing test coverage for primary acceptance criteria. | Must be addressed before completing task. |
| **MEDIUM** | Suboptimal query pattern, loose typing (`any`), non-standard error formatting, or missing UI loading/empty state. | Should be addressed in current phase. |
| **LOW** | Minor style inconsistency, typo in docstring, or non-blocking code cleanups. | Can be addressed opportunistically. |

---

## 3. Review Report Template

Structure the final code review output as follows:

```markdown
### Code Review Summary: [Target Module / Task ID]

**Overall Assessment:** [APPROVED / APPROVED WITH COMMENTS / CHANGES REQUESTED]

#### 1. Severity Breakdown
- Critical: X
- High: Y
- Medium: Z
- Low: W

#### 2. Detailed Findings
- **[CRITICAL] [Category]:** Description of issue, file location, and recommended remediation.
- **[HIGH] [Category]:** Description of issue, file location, and recommended remediation.

#### 3. Positive Observations
- Highlight clean patterns, solid typing, or thorough test cases.

#### 4. Required Next Steps
- Concrete list of fixes required before marking task COMPLETED.
```
