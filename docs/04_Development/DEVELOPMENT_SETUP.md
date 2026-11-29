# Local Development Setup & Environment Guide — DocuMind AI

**Document Version:** 1.0.0  
**Target Hardware:** 8GB RAM Developer Machine (Windows / macOS / Linux) with Intel Integrated Graphics  
**Target Runtimes:** Python 3.11+, Node.js 20+, Ollama 0.3+  

---

## 1. System Prerequisites Checklist

Before setting up the project, ensure the following runtimes are installed on your workstation:

- [ ] **Python 3.11 or higher** (`python --version`)
- [ ] **Node.js 20 LTS or higher** (`node --version`) and **npm** (`npm --version`)
- [ ] **Ollama** installed and available in PATH (`ollama --version`)
- [ ] **Git** installed (`git --version`)
- [ ] **MongoDB Atlas Account** (Free M0 cluster tier)

---

## 2. Step 1: Ollama Local LLM Setup

DocuMind AI utilizes `Qwen2.5 3B Instruct` running on CPU via Ollama.

### 2.1 Start Ollama Service
Ensure the Ollama daemon is active:
```powershell
# Windows: Ollama usually runs in system tray. Verify via:
curl http://localhost:11434/api/version
```

### 2.2 Pull Required Model Weights
Run the following command to download the 3B quantized model:
```bash
ollama pull qwen2.5:3b
```
*(Approx. download size: 1.9 GB)*

### 2.3 Verify Model Execution
Test that the model runs cleanly on CPU:
```bash
ollama run qwen2.5:3b "Hello DocuMind AI, are you ready?"
```
Type `/bye` to exit the CLI chat once verified.

---

## 3. Step 2: MongoDB Atlas Free Cluster & Vector Index Setup

To avoid burning local RAM on database processes, DocuMind AI connects to a remote MongoDB Atlas M0 (512MB free) cluster.

### 3.1 Create Database & User
1. Log in to [MongoDB Atlas](https://cloud.mongodb.com/).
2. Create an **M0 Free Shared Cluster** (e.g., AWS / us-east-1 or closest region).
3. Under **Database Access**, create a user (e.g. `documind_admin`) with password.
4. Under **Network Access**, add `0.0.0.0/0` (Allow Access from Anywhere) for local dev.
5. Retrieve your connection string URI:
   ```
   mongodb+srv://documind_admin:<password>@cluster0.abcde.mongodb.net/documind_db?retryWrites=true&w=majority
   ```

### 3.2 Create Atlas Vector Search Index
1. In Atlas, navigate to **Atlas Search & Vector Search** tab.
2. Select **Create Search Index** -> choose **Atlas Vector Search (JSON Editor)**.
3. Select database `documind_db` and collection `document_chunks`.
4. Name the index: `vector_index_chunks`.
5. Paste the configuration JSON:
```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 384,
      "similarity": "cosine"
    },
    {
      "type": "filter",
      "path": "org_id"
    },
    {
      "type": "filter",
      "path": "workspace_id"
    },
    {
      "type": "filter",
      "path": "document_id"
    }
  ]
}
```
6. Click **Save and Build Index**.

---

## 4. Step 3: Backend Setup (FastAPI)

### 4.1 Activate Virtual Environment
From the project root:
```powershell
# Windows PowerShell
cd d:\project\DocuMind-AI\backend
.\venv\Scripts\Activate.ps1
```

### 4.2 Install Python Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```
*(Dependencies include `pymongo>=4.9.0,<5.0.0` for the official PyMongo Async API, `fastapi`, `fastembed`, `pypdf`, `python-docx`, and `pydantic`)*

### 4.3 Configure Environment Variables
Copy `.env.example` to `backend/.env` (or project root `.env`):
```bash
cp ../.env.example .env
```
Ensure the following keys are populated in your `.env`:
```ini
ENVIRONMENT=development
PORT=8000
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-url>/documind_db
DATABASE_NAME=documind_db
JWT_SECRET_KEY=dev_secret_key_change_in_production_min_32_chars_123456
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
# Primary embedding model (requires 'passage: ' and 'query: ' prefixes):
EMBEDDING_MODEL=intfloat/multilingual-e5-small
# Tested out-of-the-box FastEmbed native alternative:
# EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSIONS=384
```

### 4.4 Start Backend Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Interactive Swagger API Documentation: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

---

## 5. Step 4: Frontend Setup (React + Vite + Tailwind)

### 5.1 Initialize & Install Dependencies
Open a second terminal:
```powershell
cd d:\project\DocuMind-AI\frontend
npm install
```

### 5.2 Configure Frontend Environment
Ensure `frontend/.env` contains:
```ini
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

### 5.3 Start Vite Development Server
```bash
npm run dev -- --port 5173
```
- Access application in browser: `http://localhost:5173`

---

## 6. Memory Optimization Guidelines for 8GB RAM Workstations

When developing on an 8GB RAM machine with Intel integrated graphics, adhere to the following rules based on verified hardware benchmarking:

1. **Distinguish Disk Size from Runtime RAM:**
   - Model download file size on disk is **1.93 GB** (`qwen2.5:3b` Q4_K_M GGUF).
   - Actual runtime RAM consumption during active inference is **~2.30 GB – 2.50 GB** (1.95GB weights + ~200MB KV-cache + scratch buffers + Ollama daemon).
2. **Cap Ollama Context (`num_ctx: 4096`):**
   - Never increase `num_ctx` beyond 4096 in `.env` or Ollama options during local development. A 32K context window causes the KV cache to expand by >1.2GB, causing instant memory thrashing.
3. **Single LLM Concurrency:**
   - Ollama on a quad-core CPU handles strictly **1 active generation stream at a time**. Concurrent chat prompts will be serialized via backend `asyncio.Semaphore(1)` to maintain generation throughput at 8–15 tokens/sec.
4. **Lazy-Load Embeddings via ONNX:**
   - The embedding engine (`fastembed`) runs via ONNX Runtime without loading PyTorch, maintaining a working footprint under 160MB RAM.
5. **Close Unnecessary Host Applications:**
   - Close memory-intensive background apps (Slack, Teams, Spotify, extra browser tabs) before running RAG inference to guarantee >1.0 GB of unallocated OS headroom.
6. **Check Live Memory Footprint:**
   ```powershell
   Get-Process python, ollama_app, node -ErrorAction SilentlyContinue | Select-Object ProcessName, Id, @{Name="WorkingSet_MB"; Expression={[math]::round($_.WorkingSet64 / 1MB, 2)}}
   ```
