"""Check that retrieved text contains the expected fact: python evaluate.py"""
import tempfile
from pathlib import Path

from app import main

CASES = [  # (question, text that the top passage must contain)
    ("How many annual leave days do employees receive?", "18 days"),
    ("How far ahead should I request leave?", "five working days"),
    ("How often can I work from home?", "two days per week"),
    ("Who do I contact about account access?", "helpdesk@example.com"),
    ("When must expense claims be submitted?", "30 days"),
]

with tempfile.TemporaryDirectory() as tmp:
    main.DB_PATH = Path(tmp) / "eval.db"
    main.init_db()
    text = Path("sample_data/company_faq.txt").read_text(encoding="utf-8")
    # One chunk per FAQ section, so that ranking is actually tested.
    with main.connect() as con:
        for i, section in enumerate(text.strip().split("\n\n")):
            con.execute("INSERT INTO documents(id,filename,created_at) VALUES(?,?,'')", (i + 1, f"s{i}"))
            con.execute("INSERT INTO chunks(document_id,chunk_index,content) VALUES(?,0,?)", (i + 1, section))
    hits = 0
    for question, expected in CASES:
        found = main.retrieve(question, 1)
        ok = bool(found) and expected in found[0][2]
        hits += ok
        print("PASS" if ok else "MISS", question)
    print(f"hit@1: {hits}/{len(CASES)}")
