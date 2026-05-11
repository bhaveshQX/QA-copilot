# QA Copilot – AI-Powered Testing Intelligence Platform

> Multi-agent AI platform for test case generation, report analysis, and debugging powered by Groq + LLaMA 3.

## Architecture

```
Frontend (Next.js) → FastAPI Backend → AI Orchestrator → Groq API (LLaMA 3)
                                     ↓
                              PostgreSQL + Redis + FAISS
```

### AI Agents
| Agent | Model | Purpose |
|-------|-------|---------|
| Generator | llama3-70b | Create test cases from requirements |
| Reviewer | llama3-8b | Deduplicate & improve quality |
| Coverage | llama3-70b | Find missing test scenarios |
| Report Analyzer | llama3-70b | Cluster failures, detect flaky tests |
| Debug | llama3-70b | Root cause analysis + fix suggestions |

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Groq API key (free at https://console.groq.com)
- Redis (optional - falls back to in-memory cache)

### 1. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env and set GROQ_API_KEY

# Start server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
npm install

# Configure environment
copy .env.local.example .env.local

# Start dev server
npm run dev
```

### 3. Database Setup

```bash
# Create database
createdb qa_copilot

# Run schema
psql -d qa_copilot -f database/schema.sql
```

## Docker Deployment

The fastest way to get started is using Docker Compose.

### 1. Configure Environment
Create a `.env` file in the root directory (or ensure your environment variables are set):
```bash
GROQ_API_KEY=your_groq_api_key_here
```

### 2. Choose Your Workflow

#### Option A: Full Stack (Automated)
Run the entire application (Frontend, Backend, DB, Redis) in containers:
```bash
docker compose up --build
```
*Access the app at: http://localhost:3000*

#### Option B: Infrastructure Only (Recommended for Dev)
Start only the Database and Redis in Docker, while running the Frontend and Backend locally for faster development:
```bash
# 1. Start DB & Redis
docker compose up -d postgres redis

# 2. Run Backend (in /backend)
uvicorn app.main:app --reload

# 3. Run Frontend (in /frontend)
npm run dev
```

### Common Commands Reference

| Command | When to use it |
| :--- | :--- |
| `docker compose up --build` | Use this the **first time** or whenever you **change your code** (rebuilds images). |
| `docker compose up -d` | Use this to **start** services in the background if images are already built. |
| `docker compose stop` | Use this to **stop** services without removing them. |
| `docker compose start` | Use this to **start** services that were previously stopped. |
| `docker compose logs -f` | Use this to **view logs** in real-time. |
| `docker compose down` | Use this to **stop and remove** all containers and networks. |
| `docker compose down -v` | Same as above, but also **deletes your data** (volumes). |

### Troubleshooting
- **Build Speed**: I've optimized the build process with `.dockerignore` files to exclude heavy folders like `venv` and `node_modules`.
- **Prerender Errors**: If you encounter Next.js prerender errors, ensure your Backend is reachable or that `useSearchParams` is wrapped in a `<Suspense>` boundary.



## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/ai/generate-test-cases` | Multi-agent test generation (SSE) |
| POST | `/api/ai/analyze-report` | Report analysis (SSE) |
| POST | `/api/ai/debug` | Debug analysis |
| POST | `/api/ai/create-bugs` | Auto-create bugs |
| GET | `/api/ai/insights` | Retrieve AI insights |
| CRUD | `/api/projects` | Project management |
| CRUD | `/api/tests` | Test case management |
| POST | `/api/reports/upload` | Upload execution report |
| POST | `/api/webhooks/ci` | CI/CD webhook |

## Tech Stack
- **Frontend**: Next.js 15, TypeScript, Zustand
- **Backend**: FastAPI, SQLAlchemy, Pydantic
- **AI**: Groq API, LLaMA 3 (70B + 8B)
- **Database**: PostgreSQL, Redis (optional), FAISS
- **Infra**: Docker, Docker Compose

## Cost
All infrastructure is **free and open-source**:
- Redis: Free (open-source, runs locally)
- PostgreSQL: Free (open-source)
- FAISS: Free (open-source, by Meta)
- Groq API: Free tier available
