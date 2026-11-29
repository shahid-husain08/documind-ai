# Deployment & Operations Guide — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved Operations Specification  
**Deployment Modes:** Local Containerized Dev & Production Cloud SaaS  

---

## 1. Deployment Topology & Container Architecture

DocuMind AI is containerized using Docker, allowing it to be deployed identically across local workstations, staging environments, and production cloud infrastructure.

```mermaid
flowchart TD
    subgraph Client["Client Traffic"]
        Browser["User Browser / SPA"]
    end

    subgraph ReverseProxy["Ingress & Edge"]
        Nginx["Nginx Reverse Proxy / Cloud Ingress\n(SSL Termination, Static Assets)"]
    end

    subgraph AppCluster["Application Tier (Docker Containers)"]
        API1["FastAPI Node 1 (Uvicorn Async)"]
        API2["FastAPI Node 2 (Uvicorn Async)"]
        Worker["Background Celery Worker (Phase 2)"]
    end

    subgraph AICluster["AI Inference Tier"]
        OllamaHost["Ollama Host / GPU Server\n(qwen2.5:3b)"]
    end

    subgraph Persistence["Managed Cloud Services"]
        Atlas[("MongoDB Atlas M0/M10+\n(Documents + Vector Search)")]
        S3Bucket[("AWS S3 / MinIO Object Storage\n(Raw PDF/DOCX Binaries)")]
    end

    Browser --> Nginx
    Nginx -->|Static Assets| Browser
    Nginx -->|/api/*| API1
    Nginx -->|/api/*| API2
    API1 --> Atlas
    API2 --> Atlas
    API1 --> S3Bucket
    API2 --> S3Bucket
    API1 --> OllamaHost
    API2 --> OllamaHost
    API1 --> Worker
    Worker --> Atlas
    Worker --> S3Bucket
```

---

## 2. Docker Container Specifications

### 2.1 Backend Dockerfile (`backend/Dockerfile`)
```dockerfile
# Multi-stage Python Build
FROM python:3.11-slim as builder

WORKDIR /app

# Install system build dependencies for libmagic
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final Runtime Image
FROM python:3.11-slim as runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder
COPY --from=builder /root/.local /root/.local
COPY app/ ./app/

# Create non-root system user for security
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

### 2.2 Frontend Dockerfile (`frontend/Dockerfile`)
```dockerfile
# Stage 1: Build React Application
FROM node:20-alpine as builder

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

# Stage 2: Serve via High-Performance Nginx
FROM nginx:1.27-alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

### 2.3 Nginx Configuration (`frontend/nginx.conf`)
```nginx
server {
    listen 80;
    server_name localhost;

    location / {
        root /usr/share/nginx/html;
        index index.html index.htm;
        try_files $uri $uri/ /index.html;
    }

    # Proxy API requests to backend
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Support SSE streaming without buffering
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 600s;
    }
}
```

---

## 3. Local Multi-Container Orchestration (`docker-compose.yml`)

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
      - MONGODB_URI=${MONGODB_URI}
      - DATABASE_NAME=documind_db
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - OLLAMA_HOST=http://host.docker.internal:11434
      - OLLAMA_MODEL=qwen2.5:3b
      - EMBEDDING_MODEL=intfloat/multilingual-e5-small
    extra_hosts:
      - "host.docker.internal:host-gateway"
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped
```

---

## 4. Production Hosting Options

| Hosting Provider | Service Type | Suitability | Notes |
| :--- | :--- | :--- | :--- |
| **Render / Railway** | Managed Containers | High (Fastest setup) | Deploy backend Web Service and static frontend; connect to remote Atlas and Ollama server. |
| **AWS ECS / Fargate** | Serverless Containers | High (Enterprise Scale) | Stateless FastAPI containers with autoscaling; raw files in Amazon S3. |
| **Dedicated Linux VPS (Hetzner / DigitalOcean)** | Bare Metal / Docker | High (Cost Efficiency) | Host backend, frontend, and dedicated GPU/CPU Ollama daemon on a single high-spec server. |

---

## 5. Operations & Health Monitoring

1. **Liveness & Readiness Probes:**
   - `GET /health` checks connectivity to MongoDB Atlas and Ollama.
   - Probes return HTTP 200 when ready; failure triggers container restart.
2. **Zero-Downtime Rolling Deploys:**
   - Stateless backend nodes allow rolling container updates without terminating in-flight SSE streams prematurely.
3. **Log Aggregation:**
   - Output structured JSON logs to `stdout`/`stderr` captured by Docker logging drivers (e.g., Fluentd, CloudWatch, Datadog).
