# CricMind AI

AI-powered cricket analytics, scouting, auction optimization, and match intelligence platform.

> **Current Status:** Module 1 — Project Setup & Architecture

---

## Folder Structure

```text
cricmind-ai/
├── backend/                  # FastAPI backend (Python 3.11+)
│   ├── app/
│   │   ├── api/
│   │   │   └── health.py     # GET /api/health endpoint
│   │   ├── core/
│   │   │   └── config.py     # pydantic-settings configuration
│   │   └── main.py           # FastAPI app, CORS, router registration
│   ├── .env.example          # Environment template
│   ├── .env                  # Local environment variables (gitignored)
│   ├── requirements.txt      # Python dependencies
│   └── venv/                 # Python virtual environment (gitignored)
├── frontend/                 # Next.js (App Router, TypeScript, Tailwind CSS)
│   ├── src/
│   │   └── app/
│   │       └── page.tsx      # Landing page with live backend status check
│   ├── .env.local.example    # Frontend environment template
│   └── package.json
├── database/                 # PostgreSQL 16 schema & ingestion (Module 2)
│   ├── schema.sql
│   ├── seed.sql
│   └── ingest_cricsheet.py
├── data/
│   └── cricsheet/            # Drop extracted Cricsheet IPL JSON/CSV files here
├── docs/
│   └── README.md             # Setup & architecture documentation
├── .gitignore
├── GEMINI.md
└── start.bat                 # Windows one-command launcher
```

---

## Prerequisites (Windows)

- **Python 3.11+** (`python --version`)
- **Node.js 20+** and **npm** (`node --version`)
- **PostgreSQL 16** (needed starting in Module 2)

---

## Local Setup (Windows)

### 1. Backend Setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` if it does not already exist:

```powershell
Copy-Item .env.example .env
```

### 2. Frontend Setup

```powershell
cd frontend
npm install
Copy-Item .env.local.example .env.local
```

> **Note:** If PowerShell blocks `npm` due to execution policy, use `npm.cmd` in PowerShell or run commands in Command Prompt (`cmd`).

---

## Running Locally

### Option A: One-Command Windows Launcher

From the repository root (`d:\cricmind-ai`):

```bat
start.bat
```

This opens two terminal windows:
- **FastAPI Backend:** `http://localhost:8000` (Health: `http://localhost:8000/api/health`, Docs: `http://localhost:8000/docs`)
- **Next.js Frontend:** `http://localhost:3000`

### Option B: Manual Startup

**Terminal 1 (Backend):**
```powershell
cd backend
.\venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm.cmd run dev
```

---

## Verification

1. **Backend Health Check:**
   Open `http://localhost:8000/api/health` or run:
   ```powershell
   Invoke-RestMethod http://localhost:8000/api/health
   ```
   Expected response:
   ```json
   { "status": "ok", "project": "CricMind AI", "module": 1 }
   ```
2. **Frontend UI:**
   Open `http://localhost:3000` in your browser and confirm the **Backend API** status badge displays **Connected**.
