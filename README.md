# KnowFlow — AI Knowledge Base & RAG Assistant

A locally runnable MVP demonstrating document ingestion, chunking, retrieval-augmented question answering, REST APIs, SQL persistence, and optional LLM API integration.
## Screenshots

### Answer with source reference
<img width="100%" alt="Answer with source" src="https://github.com/user-attachments/assets/e07b6517-c120-4eb4-81f6-c2250f25ba84" />

### Question not covered by the documents
<img width="100%" alt="Question not covered" src="https://github.com/user-attachments/assets/8cb15137-dbc7-44f1-a66a-5c2074b0f922" />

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
git clone https://github.com/abhisheksahu6652-coder/KnowFlow.git
cd KnowFlow
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000

Upload `sample_data/company_faq.txt`, then ask: `How many annual leave days do employees receive?`

## Optional LLM setup (Google Gemini)
Copy `.env.example` to `.env` and set:
```
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gemini-3.6-flash
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
```
Then start with `uvicorn app.main:app --env-file .env`.
Never commit `.env`. Without a key, the app shows the retrieved passages instead.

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
docker run --rm -p 8000:8000 --env-file .env knowflow
```

The Docker image was built and tested locally on Windows with Docker Desktop, including Gemini-generated answers.

Also available: `DELETE /api/documents/{id}`.


## Known limitations
Retrieval is BM25 keyword search, so it can miss paraphrases (run `evaluate.py` to see).
There are no embeddings, PDF support or per-user accounts. Docker data is lost when the container is removed.
