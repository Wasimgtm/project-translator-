"""app.py - LonBridge REST API (Flask prototype).

Run:   python app.py
Open:  http://127.0.0.1:5000

Endpoints (Table 5.3 of the report):
  GET  /api/translate?q=               Translate English to Meiteilon
  GET  /api/transliterate?q=&to=       Roman <-> Meetei Mayek
  GET  /api/lessons/<id>               Words in a lesson
  GET  /api/word-of-the-day            Random approved word
  POST /api/words                      Add a word (pending review)
  POST /api/words/<id>/approve         Reviewer approves a word
  POST /api/progress                   Save learner progress

Added for the web UI (read-only):
  GET  /api/words?status=pending       Words waiting for review
  GET  /api/progress/<user_id>         Words a learner knows
"""
from flask import Flask, jsonify, request, render_template, g

import database
from translator import Translator
from translit import transliterate, mayek_to_roman

app = Flask(__name__)
app.json.ensure_ascii = False   # show Meetei Mayek letters as-is, not \uXXXX


# ---------------------------------------------------------------------------
# Database connection: one per request, closed automatically afterwards
# ---------------------------------------------------------------------------
def db():
    if "con" not in g:
        g.con = database.init_db()
    return g.con


@app.teardown_appcontext
def close_db(_exc):
    con = g.pop("con", None)
    if con:
        con.close()


def error(message, code=400):
    """Small helper: return a JSON error with an HTTP status code."""
    return jsonify({"error": message}), code


# ---------------------------------------------------------------------------
# Web page
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Translation and transliteration
# ---------------------------------------------------------------------------
@app.get("/api/translate")
def translate():
    text = request.args.get("q", "")
    if not text.strip():
        return error("query 'q' is required")
    return jsonify(Translator(db()).translate(text))


@app.get("/api/transliterate")
def translit_api():
    text = request.args.get("q", "")
    to = request.args.get("to", "mayek")
    if not text.strip():
        return error("query 'q' is required")
    if to not in ("mayek", "roman"):
        return error("'to' must be 'mayek' or 'roman'")
    out = transliterate(text) if to == "mayek" else mayek_to_roman(text)
    return jsonify({"input": text, "output": out, "to": to})


# ---------------------------------------------------------------------------
# Learning
# ---------------------------------------------------------------------------
@app.get("/api/lessons/<int:lesson_id>")
def lesson(lesson_id):
    """Approved words in a lesson (learners never see pending words)."""
    rows = db().execute(
        "SELECT w.id, w.english, w.roman, w.mayek, w.audio_file FROM words w "
        "JOIN lesson_words lw ON lw.word_id = w.id "
        "WHERE lw.lesson_id = ? AND w.status = 'approved'",
        (lesson_id,)).fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/api/word-of-the-day")
def word_of_the_day():
    row = db().execute("SELECT english, roman, mayek FROM words "
                       "WHERE status = 'approved' ORDER BY RANDOM() LIMIT 1").fetchone()
    if row is None:
        return error("no approved words yet", 404)
    return jsonify(dict(row))


# ---------------------------------------------------------------------------
# Community word bank and elder review
# ---------------------------------------------------------------------------
@app.post("/api/words")
def contribute():
    """Community word bank: new entries wait for elder review."""
    data = request.get_json(silent=True) or {}
    for key in ("english", "roman"):
        if not str(data.get(key, "")).strip():
            return error(f"'{key}' is required")
    roman = data["roman"].strip().lower()
    cur = db().execute(
        "INSERT INTO words (english, roman, mayek, category, dialect, status)"
        " VALUES (?, ?, ?, ?, ?, 'pending')",
        (data["english"].strip().lower(), roman, transliterate(roman),
         data.get("category") or "general",
         data.get("dialect") or "Imphal (standard)"))
    db().commit()
    return jsonify({"id": cur.lastrowid, "status": "pending"}), 201


@app.get("/api/words")
def list_words():
    """List words by status, e.g. /api/words?status=pending for the reviewer
    screen. (Added for the web UI; not in Table 5.3 of the report.)"""
    status = request.args.get("status", "approved")
    if status not in ("pending", "approved"):
        return error("'status' must be 'pending' or 'approved'")
    rows = db().execute(
        "SELECT id, english, roman, mayek, category, dialect FROM words "
        "WHERE status = ? ORDER BY id", (status,)).fetchall()
    return jsonify([dict(r) for r in rows])


@app.post("/api/words/<int:word_id>/approve")
def approve(word_id):
    cur = db().execute("UPDATE words SET status = 'approved' WHERE id = ?", (word_id,))
    db().commit()
    if cur.rowcount == 0:
        return error(f"word {word_id} not found", 404)
    return jsonify({"id": word_id, "status": "approved"})


# ---------------------------------------------------------------------------
# Learner progress
# ---------------------------------------------------------------------------
@app.post("/api/progress")
def progress():
    d = request.get_json(silent=True) or {}
    if "user_id" not in d or "word_id" not in d:
        return error("'user_id' and 'word_id' are required")
    db().execute("INSERT OR REPLACE INTO progress VALUES (?, ?, ?)",
                 (d["user_id"], d["word_id"], int(d.get("known", 1))))
    db().commit()
    n = db().execute("SELECT COUNT(*) FROM progress WHERE user_id = ? AND known = 1",
                     (d["user_id"],)).fetchone()[0]
    return jsonify({"user_id": d["user_id"], "words_known": n})


@app.get("/api/progress/<int:user_id>")
def get_progress(user_id):
    """How many words a learner knows, and which ones.
    (Added for the web UI; not in Table 5.3 of the report.)"""
    ids = [r[0] for r in db().execute(
        "SELECT word_id FROM progress WHERE user_id = ? AND known = 1", (user_id,))]
    return jsonify({"user_id": user_id, "words_known": len(ids), "known_word_ids": ids})


if __name__ == "__main__":
    app.run(debug=True)
