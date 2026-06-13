# ExamPilot AI

Developer: Black1hp

ExamPilot AI converts study materials into summaries, flashcards, quizzes, and revision plans. This repository contains a React + Electron desktop frontend and a Python FastAPI backend.

## Current Scope

Phase 1 is implemented as a runnable scaffold:

- PDF and PPT upload API
- Text extraction service using PyMuPDF and python-pptx
- AI summarization endpoint with provider abstraction
- Mock AI mode for local development without API keys
- React desktop UI for upload, summaries, flashcards, quizzes, roadmap, and exam countdowns
- PostgreSQL service definition for the production database path

Phase 2 and Phase 3 surfaces are present in the API/UI so the product can grow without restructuring.

## Project Structure

```text
exampilot-ai/
  backend/
    app/
      main.py
      core/
      models/
      services/
    requirements.txt
  frontend/
    electron/
    src/
    package.json
  docker-compose.yml
  .env.example
```

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend defaults to `AI_PROVIDER=mock`, so uploads and study generation work without external API keys.

## Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

The Electron app starts Vite on `http://127.0.0.1:5174` and opens the desktop shell. The React dev server expects the backend at `http://127.0.0.1:8000`.

## PostgreSQL

Start PostgreSQL for development:

```powershell
docker compose up -d postgres
```

Then set:

```text
DATABASE_URL=postgresql+psycopg://exampilot:exampilot@localhost:5432/exampilot
```

The current API uses an in-memory study session store to keep the Phase 1 scaffold fast to run. The database configuration and compose service are ready for moving persisted documents, generated study assets, users, and plans into PostgreSQL.

## AI Providers

Set `AI_PROVIDER` to one of:

- `mock`
- `openai`
- `claude`
- `gemini`

Then provide the matching key in `.env`.

## Roadmap

Phase 1:

- Upload files
- Summaries

Phase 2:

- Flashcards
- Quiz generator

Phase 3:

- Voice tutor
- Smart revision
- Arabic-first tutor mode
- Difficulty analysis
