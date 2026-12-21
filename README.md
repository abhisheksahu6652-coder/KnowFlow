# KnowFlow — AI Knowledge Base & RAG Assistant

A locally runnable AI-powered document Question Answering system demonstrating document ingestion, text chunking, BM25-based retrieval, Retrieval-Augmented Generation (RAG), REST APIs, SQLite persistence, and optional LLM integration.

## Screenshots

### Answer with Source Reference

<img width="100%" alt="Answer with source" src="https://github.com/user-attachments/assets/e07b6517-c120-4eb4-81f6-c2250f25ba84" />

### Question Not Covered by the Documents

<img width="100%" alt="Question not covered" src="https://github.com/user-attachments/assets/8cb15137-dbc7-44f1-a66a-5c2074b0f922" />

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
- Extract text and split documents into overlapping chunks.
- Store processed document chunks in SQLite.
- Retrieve relevant information using BM25 keyword ranking.
- Optional OpenAI-compatible Chat Completions API integration.
- Google Gemini support through an OpenAI-compatible API endpoint.
- No-key fallback returns relevant retrieved source excerpts.
- Display source filenames and BM25 relevance scores with answers.
- Chat history and document listing endpoints.
- Simple browser-based user interface.
- REST API documentation through Swagger UI.
- Docker support for local containerized execution.

## System Architecture

KnowFlow follows a document-based Retrieval-Augmented Generation (RAG) architecture. It processes uploaded documents, splits extracted text into overlapping chunks, stores the processed data in SQLite, and retrieves relevant information using BM25 keyword ranking.

When an LLM API is configured, the retrieved passages are used as context for generating answers. Otherwise, the application returns relevant source excerpts as a fallback.

### Architecture Diagram

```mermaid
flowchart TD
    A([User]) --> B[Browser Interface]
    B --> C[FastAPI Backend]
    C --> D{User Action}

    D -->|Upload| E[File Validation]
    E --> F[Text Extraction]
    F --> G[Text Chunking]
    G --> H[(SQLite Database)]

    D -->|Ask Question| I[Question Processing]
    I --> J[BM25 Retrieval]
    H --> J
    J --> K[Rank Relevant Chunks]

    K --> L{LLM API Configured?}
    L -->|Yes| M[OpenAI-Compatible API]
    M --> N[Google Gemini]

    L -->|No| O[Source Excerpts]

    N --> P[Answer with Sources]
    O --> P
    P --> Q[Display Answer]
```

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Retrieval | BM25 Ranking |
| Database | SQLite |
| LLM Integration | OpenAI-Compatible Chat Completions API |
| Supported LLM | Google Gemini |
| API Documentation | Swagger / OpenAPI |
| Testing | Pytest |
| Containerization | Docker |

## Project Structure

```text
KnowFlow/
│
├── .github/
│   └── workflows/
│
├── app/
│
├── sample_data/
│
├── static/
│
├── tests/
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── evaluate.py
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Run on Windows

### 1. Clone the Repository

```powershell
git clone https://github.com/abhisheksahu6652-coder/KnowFlow.git
cd KnowFlow
```

### 2. Create a Virtual Environment

```powershell
py -m venv .venv
```

### 3. Activate the Environment

```powershell
.venv\Scripts\activate
```

### 4. Install Dependencies

```powershell
py -m pip install -r requirements.txt
```

### 5. Start the Application

```powershell
uvicorn app.main:app --reload
```

Open the application:

http://127.0.0.1:8000

### 6. Try a Sample Question

Upload:

`sample_data/company_faq.txt`

Ask:

`How many annual leave days do employees receive?`

The application retrieves relevant document passages and displays the answer with source references.

## Optional LLM Setup — Google Gemini

KnowFlow supports an optional LLM integration through an OpenAI-compatible Chat Completions API.

### 1. Create an Environment File

Copy `.env.example` to `.env`.

```powershell
Copy-Item .env.example .env
```

### 2. Configure Environment Variables

```env
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gemini-3.6-flash
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
```

Use a model ID currently available in your Google AI Studio account.

### 3. Start the Application with LLM Configuration

```powershell
uvicorn app.main:app --env-file .env
```

**Note:** Without an API key, KnowFlow continues to work using its source-excerpt fallback mechanism.

Never commit your `.env` file or expose API keys publicly.

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check application health |
| POST | `/api/documents` | Upload a document |
| GET | `/api/documents` | List uploaded documents |
| DELETE | `/api/documents/{id}` | Delete a document |
| POST | `/api/ask` | Ask a question |
| GET | `/api/history` | Retrieve chat history |
| GET | `/docs` | Interactive Swagger API documentation |

### Example Question Request

```json
{
  "question": "How many annual leave days do employees receive?",
  "top_k": 4
}
```

## Configuration, Testing and Docker

### Optional API Key Protection

Set `APP_API_KEY` in your `.env` file to enable API key protection for the supported document, question, and history routes.

### Run Tests

Install development dependencies:

```powershell
py -m pip install -r requirements-dev.txt
```

Run the test suite:

```powershell
pytest -q
```

### Evaluate Retrieval Performance

```powershell
py evaluate.py
```

### Run with Docker

Build the Docker image:

```powershell
docker build -t knowflow .
```

Run the container:

```powershell
docker run --rm -p 8000:8000 --env-file .env knowflow
```

Open:

http://127.0.0.1:8000

**Docker Status:** The Docker image has been built and tested locally on Windows using Docker Desktop, including testing with Gemini-generated answers.

This project currently supports local execution and containerization. Public cloud deployment is not yet configured.

## Known Limitations

- Retrieval currently uses BM25 keyword ranking and may miss semantically similar questions or paraphrases.
- No vector embeddings or vector database integration.
- PDF document ingestion is not currently supported.
- No per-user authentication or account management.
- SQLite is used for local persistence.
- Docker data is not retained after container removal unless a persistent volume is configured.
- LLM-generated answers depend on the availability and configuration of the external API.

## Future Improvements

- Add semantic search using vector embeddings.
- Support PDF and additional document formats.
- Introduce user authentication and access control.
- Add persistent Docker volumes.
- Deploy the application to a cloud platform.
- Improve retrieval with hybrid search combining keyword and semantic retrieval.

## Author

**Abhishek Sahu**  
MCA (Data Science & Informatics)  
National Institute of Technology, Patna

- GitHub: https://github.com/abhisheksahu6652-coder
- LinkedIn: https://www.linkedin.com/in/abhishek-sahu-a63b85231/

## Acknowledgements

KnowFlow was independently developed by Abhishek Sahu as a portfolio project to demonstrate skills in Python, FastAPI, document processing, BM25 retrieval, SQLite, REST APIs, Docker, and LLM integration.


