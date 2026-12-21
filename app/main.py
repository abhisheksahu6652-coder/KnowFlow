import math
import os
import re
import secrets
import sqlite3
from collections import Counter
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import httpx
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("KNOWFLOW_DB", ROOT / "knowflow.db"))
STATIC_DIR = ROOT / "static"

@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield


def require_key(x_api_key: str = Header(default="")):
    """Protect write routes when APP_API_KEY is set."""
    expected = os.getenv("APP_API_KEY", "")
    if expected and not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Missing or wrong X-API-Key header.")


app = FastAPI(title="KnowFlow - RAG Knowledge Assistant", version="1.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@contextmanager
def connect():
    """Commit on success, roll back on error, and always close."""
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()


def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            content TEXT NOT NULL,
            FOREIGN KEY(document_id) REFERENCES documents(id)
        );
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            sources TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)


def split_chunks(text: str, chunk_size: int = 850, overlap: int = 120) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how i if in is it many much my of on or "
    "our should that the their there they this to was we what when where which who why will "
    "with you your".split()
)


def tokenize(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9_]{2,}", text.lower())
    # Light plural stripping so "claim" matches "claims".
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in words if w not in STOPWORDS]


def retrieve(question: str, top_k: int = 4, k1: float = 1.5, b: float = 0.75):
    """Rank chunks with Okapi BM25."""
    q_terms = set(tokenize(question))
    with connect() as con:
        rows = con.execute("""
            SELECT chunks.content, documents.filename
            FROM chunks JOIN documents ON documents.id = chunks.document_id
        """).fetchall()
    docs = [(row, Counter(tokenize(row["content"]))) for row in rows]
    if not q_terms or not docs:
        return []
    avg_len = sum(sum(c.values()) for _, c in docs) / len(docs) or 1
    df = {t: sum(1 for _, c in docs if t in c) for t in q_terms}

    scored = []
    for row, counts in docs:
        length = sum(counts.values())
        score = 0.0
        for t in q_terms:
            tf = counts[t]
            if tf:
                idf = math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5))
                score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / avg_len))
        if score:
            scored.append((score, row["filename"], row["content"]))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:max(1, min(top_k, 8))]


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1500)
    top_k: int = Field(default=4, ge=1, le=8)


async def generate_answer(question: str, retrieved):
    if not retrieved:
        return "I could not find relevant information in the uploaded knowledge base. Upload a document or ask a question covered by your documents."
    context = "\n\n".join(
        f"[Source: {name}]\n{content}" for _, name, content in retrieved
    )
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        # A working no-key fallback, deliberately limited to retrieved source text.
        excerpts = []
        for _, name, content in retrieved[:3]:
            excerpts.append(f"From {name}: {content[:420].strip()}")
        return "I found these relevant passages in your documents:\n\n" + "\n\n".join(excerpts)

    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    prompt = (
        "Answer the user's question using ONLY the supplied context. "
        "If the context does not contain the answer, say so. "
        "Cite source filenames in square brackets. Do not invent facts.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {question}"
    )
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a careful retrieval-grounded support assistant."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "knowflow"}


@app.post("/api/documents", dependencies=[Depends(require_key)])
async def upload_document(file: UploadFile = File(...)):
    filename = Path(file.filename or "upload.txt").name
    suffix = Path(filename).suffix.lower()
    if suffix not in {".txt", ".md"}:
        raise HTTPException(400, "Only .txt and .md files are supported in this MVP.")
    raw = await file.read(2_000_001)
    if len(raw) > 2_000_000:
        raise HTTPException(413, "File too large. Maximum size is 2 MB.")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(400, "Please upload a UTF-8 text or Markdown file.")
    pieces = split_chunks(content)
    if not pieces:
        raise HTTPException(400, "The uploaded file is empty.")
    now = datetime.now(timezone.utc).isoformat()
    with connect() as con:
        cur = con.execute(
            "INSERT INTO documents(filename, created_at) VALUES (?, ?)",
            (filename, now),
        )
        doc_id = cur.lastrowid
        con.executemany(
            "INSERT INTO chunks(document_id, chunk_index, content) VALUES (?, ?, ?)",
            [(doc_id, i, piece) for i, piece in enumerate(pieces)],
        )
    return {"message": "Document indexed successfully", "document_id": doc_id,
            "filename": filename, "chunks_created": len(pieces)}


@app.get("/api/documents", dependencies=[Depends(require_key)])
def list_documents():
    with connect() as con:
        rows = con.execute("""
            SELECT d.id, d.filename, d.created_at, COUNT(c.id) AS chunks
            FROM documents d LEFT JOIN chunks c ON c.document_id = d.id
            GROUP BY d.id ORDER BY d.id DESC
        """).fetchall()
    return [dict(row) for row in rows]


@app.delete("/api/documents/{document_id}", dependencies=[Depends(require_key)])
def delete_document(document_id: int):
    with connect() as con:
        con.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
        if not con.execute("DELETE FROM documents WHERE id = ?", (document_id,)).rowcount:
            raise HTTPException(404, "Document not found.")
    return {"message": "Document deleted", "document_id": document_id}


@app.post("/api/ask", dependencies=[Depends(require_key)])
async def ask(payload: AskRequest):
    retrieved = retrieve(payload.question, payload.top_k)
    try:
        answer = await generate_answer(payload.question, retrieved)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"LLM provider returned HTTP {exc.response.status_code}. Check API key/model settings.")
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise HTTPException(502, f"LLM request failed: {str(exc)}")
    sources = [{"filename": name, "score": round(score, 4)} for score, name, _ in retrieved]
    now = datetime.now(timezone.utc).isoformat()
    with connect() as con:
        con.execute(
            "INSERT INTO chat_history(question, answer, sources, created_at) VALUES (?, ?, ?, ?)",
            (payload.question, answer, ", ".join(s["filename"] for s in sources), now),
        )
    return {"question": payload.question, "answer": answer, "sources": sources,
            "retrieval_count": len(retrieved), "llm_enabled": bool(os.getenv("OPENAI_API_KEY", "").strip())}


@app.get("/api/history", dependencies=[Depends(require_key)])
def history():
    with connect() as con:
        rows = con.execute(
            "SELECT id, question, answer, sources, created_at FROM chat_history ORDER BY id DESC LIMIT 20"
        ).fetchall()
    return [dict(row) for row in rows]
