"""Export subjects and cards from flashcards.db to cards.json for the static site.

Run again whenever you change cards in the database:  .venv/bin/python export_cards.py
"""
import json
import sqlite3

PREFIX = "http://127.0.0.1:8000/media/"


def fix_paths(html):
    html = html.replace(PREFIX + "https://", "https://")
    return html.replace(PREFIX, "media/")


conn = sqlite3.connect("flashcards.db")
subjects = []
for subject_id, name in conn.execute("SELECT id, name FROM subjects ORDER BY id"):
    rows = conn.execute(
        "SELECT cards.id, question, answer FROM cards JOIN topics ON cards.topic_id = topics.id "
        "WHERE topics.subject_id = ? ORDER BY cards.id",
        (subject_id,),
    )
    cards = [{"id": i, "Question": fix_paths(q or ""), "Answer": fix_paths(a or "")} for i, q, a in rows]
    subjects.append({"id": subject_id, "name": name, "cards": cards})

with open("cards.json", "w") as f:
    json.dump(subjects, f, ensure_ascii=False)
print(f"Exported {sum(len(s['cards']) for s in subjects)} cards in {len(subjects)} subjects")
