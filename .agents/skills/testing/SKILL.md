---
name: testing
description: >-
  Guides the execution, design, and verification of automated tests across the DocuMind AI testing pyramid (unit, integration, security, and AI benchmarks). Use when running tests, adding new test suites, or verifying acceptance criteria.
---

# Testing & Verification Runbook — DocuMind AI

This skill enforces the testing strategy documented in [TESTING_STRATEGY.md](file:///d:/project/DocuMind-AI/docs/04_Development/TESTING_STRATEGY.md), ensuring that all application layers are thoroughly tested before marking tasks complete.

> [!CRITICAL]
> **Zero Fabrication Rule:** Never state that a test passed, failed, or was skipped without actually executing the test command and inspecting the execution output. Always report concrete, verifiable output.

---

## 1. Testing Pyramid & Categories

DocuMind AI features must be validated across the following testing tiers:

### 1. Unit Tests (`backend/tests/unit/`)
- **Scope:** Fast, isolated tests for pure functions and utility classes.
- **Components:**
  - `test_parsers.py`: PDF (`pypdf`), DOCX (`python-docx`), and text extractors.
  - `test_chunker.py`: Recursive character chunker, token limits, overlap preservation, and metadata header injection.
  - `test_cleaners.py`: Text normalizers, control character strippers, null-byte removal.
  - `test_security.py`: Bcrypt password hashing/verification, JWT encoding/decoding, expiration checks.
  - `test_schemas.py`: Pydantic validation models, field constraints, serialization.

### 2. Integration & API Tests (`backend/tests/integration/`)
- **Scope:** End-to-end API route testing using FastAPI's `TestClient` or `httpx.AsyncClient`.
- **Components:**
  - `test_auth_api.py`: User registration, login, token refresh, and invalid credential rejection.
  - `test_tenant_isolation.py`: Cross-tenant access verification (confirming User from Org A receives 403 Forbidden when requesting Org B documents).
  - `test_rbac.py`: Role enforcement (verifying Viewer cannot upload, Member cannot delete workspace, Admin cannot alter org billing).
  - `test_documents_api.py`: Upload endpoints, file validation, list/retrieve operations.

### 3. Ingestion & File Validation Security Tests
- **MIME & Magic Byte Checks:** Rejection of renamed executable files (`.exe` renamed to `.pdf`).
- **File Size Ceiling:** Rejection of files exceeding 25.0 MB with HTTP 413 Payload Too Large.
- **Corrupted File Handling:** Graceful failure and error reporting when parsing malformed or encrypted documents.

### 4. Frontend Component Tests (`frontend/src/__tests__/`)
- **Framework:** Vitest + React Testing Library.
- **Scope:**
  - Component rendering for Loading, Empty, Success, and Error states.
  - Interactive elements: citation pill click opening the citation drawer.
  - Accessible form validation and user error feedback.

---

## 2. Test Execution Commands

Execute tests inside the project virtual environment:

### Backend Test Execution
```powershell
# Run the complete backend test suite
.\backend\venv\Scripts\python -m pytest backend/tests/ -v

# Run only unit tests
.\backend\venv\Scripts\python -m pytest backend/tests/unit/ -v

# Run only integration tests
.\backend\venv\Scripts\python -m pytest backend/tests/integration/ -v

# Run with test coverage report
.\backend\venv\Scripts\python -m pytest backend/tests/ --cov=backend/app --cov-report=term-missing
```

### Fast Verification Suite
For quick smoke tests during development:
```powershell
.\backend\venv\Scripts\python backend/test_verification.py
```

### Frontend Test Execution
```powershell
cd frontend
npm run test
npm run build
```

---

## 3. Mandatory Test Reporting Format

Every test execution report must follow this structured template:

```markdown
### Automated Test Verification Report

**Date & Time:** [YYYY-MM-DD HH:MM:SS]  
**Environment:** [Python version, OS, Virtualenv path]  
**Test Suite Executed:** [Path to executed tests]  

#### Summary
| Metric | Count |
| :--- | :--- |
| **Total Tests Executed** | X |
| **Passed** | Y |
| **Failed** | Z |
| **Skipped / Warnings** | W |
| **Execution Duration** | S.SS seconds |

#### Key Assertions Verified
1. [PASS] Assertion 1 (e.g., Cross-tenant access returned 403 Forbidden).
2. [PASS] Assertion 2 (e.g., PDF parser tracked exact page boundary).
3. [PASS] Assertion 3 (e.g., Embedding output matched 384 dimensions).

#### Unverified Integrations / Known Limitations
- [Document any mock dependencies, offline services, or environment limitations, e.g., Atlas credentials not configured].
```
