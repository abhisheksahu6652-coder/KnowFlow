# KnowFlow — AI Knowledge Base & RAG Assistant

A locally runnable MVP demonstrating document ingestion, chunking, retrieval-augmented question answering, REST APIs, SQL persistence, and optional LLM API integration.

**GitHub repository** — [KnowFlow](https://github.com/abhisheksahu6652-coder/KnowFlow)

## System Architecture

```mermaid
flowchart TD
    UI[Browser UI] --> API[FastAPI Backend]
    API --> ING[Document Ingestion]
    ING --> CH[Text Chunking]
    CH --> DB[(SQLite)]
    API --> RET[BM25 Retrieval]
    DB --> RET
    RET --> GEN[Answer Generation]
    GEN --> LLM[Optional LLM API]
    GEN --> FB[Extractive Fallback]
    GEN --> API
```

Documents are split into overlapping chunks and stored in SQLite. Questions retrieve relevant chunks using BM25. The backend generates an answer with an optional LLM or returns source excerpts as a fallback.

## Features
- Upload `.txt` and `.md` knowledge files (2 MB limit).
- Split documents into overlapping chunks and persist them in SQLite.
- Retrieve relevant chunks using BM25 ranking.
- Optional OpenAI-compatible Chat Completions API integration.
- No-key fallback returns retrieved source excerpts, so the app still works locally.
- Source filenames and BM25 scores are returned with each answer.
- Chat history and document listing endpoints.
- Simple browser UI.

## Run on Windows
```powershell
cd KnowFlow
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000

Upload `sample_data/company_faq.txt`, then ask: `How many annual leave days do employees receive?`

## Optional LLM setup
Set environment variables in the same terminal before starting Uvicorn:
```powershell
$env:OPENAI_API_KEY="your_api_key"
$env:OPENAI_MODEL="gpt-4o-mini"
$env:OPENAI_BASE_URL="https://api.openai.com/v1"
uvicorn app.main:app --reload
```
Never commit API keys. Without a key, the app uses the built-in extractive fallback.

## API
- `GET /api/health`
- `POST /api/documents` — multipart file upload
- `GET /api/documents`
- `POST /api/ask` — JSON: `{"question":"...", "top_k":4}`
- `GET /api/history`
- `GET /docs` — interactive Swagger API docs

## Configuration, tests and Docker
Copy `.env.example` to `.env`, then start with `uvicorn app.main:app --env-file .env`.
Set `APP_API_KEY` to require an `X-API-Key` header on document, question and history routes.

```powershell
py -m pip install -r requirements-dev.txt
pytest -q
py evaluate.py
docker build -t knowflow .
docker run -p 8000:8000 knowflow
```

Also available: `DELETE /api/documents/{id}`.

## Known limitations
Retrieval is BM25 keyword search, so it can miss paraphrases (run `evaluate.py` to see).
There are no embeddings, PDF support or per-user accounts. Docker data is lost when the container is removed.
