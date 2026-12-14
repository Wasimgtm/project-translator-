"""app.py - LonBridge REST API (Flask prototype).

Run:   python app.py        (or press F5 in VS Code: "▶ Start LonBridge")
Open:  http://127.0.0.1:5000

Endpoints (Table 5.3 of the report):
  GET  /api/translate?q=               Translate English to Meiteilon
  GET  /api/transliterate?q=&to=       Roman <-> Meetei Mayek
  GET  /api/lessons/<id>               Words in a lesson
  GET  /api/word-of-the-day            Random approved word
  POST /api/words                      Add a word (pending review)
  POST /api/words/<id>/approve         Reviewer approves a word
  POST /api/progress                   Save learner progress

Added for the web UI:
  GET  /api/words?status=pending       Words waiting for review
  GET  /api/progress/<user_id>         Words a learner knows, lessons done
  GET  /api/lessons                    All lessons with word counts
  POST /api/words/approve-all          Approve every pending word in a category
  POST /api/words/<id>/audio           Upload a native-speaker recording
"""
from pathlib import Path

from flask import Flask, jsonify, request, render_template, g

import database
from translator import Translator
from translit import transliterate, mayek_to_roman

app = Flask(__name__)
app.json.ensure_ascii = False   # show Meetei Mayek letters as-is, not \uXXXX

# Recordings are saved in static/audio/ and limited to 2 MB per upload.
app.config["AUDIO_DIR"] = Path(app.static_folder) / "audio"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024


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


@app.errorhandler(413)
def too_large(_e):
    return error("recording is too large (max 2 MB)", 413)


def audio_url(audio_file):
    """Web address of a recording, or None if the file does not exist yet.
    (Seed words store a planned path such as audio/ima.mp3 before anyone
    has recorded them, so we check that the file is really there.)"""
    if not audio_file:
        return None
    path = Path(app.config["AUDIO_DIR"]) / Path(audio_file).name
    if not path.is_file():
        return None
    # ?v=... makes the browser fetch a new copy after re-recording
    return f"/static/audio/{path.name}?v={path.stat().st_mtime_ns}"


def with_audio(row):
    """Turn a database row into a dict and add its audio_url."""
    d = dict(row)
    d["audio_url"] = audio_url(d.get("audio_file"))
    return d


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
    result = Translator(db()).translate(text)
    result["audio_url"] = audio_url(result.get("audio"))
    return jsonify(result)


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
@app.get("/api/lessons")
def lessons():
    """All lessons, with how many words are approved and pending in each."""
    rows = db().execute("""
        SELECT l.id, l.title, l.level,
               COALESCE(SUM(w.status = 'approved'), 0) AS words,
               COALESCE(SUM(w.status = 'pending'), 0)  AS pending
        FROM lessons l
        LEFT JOIN lesson_words lw ON lw.lesson_id = l.id
        LEFT JOIN words w ON w.id = lw.word_id
        GROUP BY l.id ORDER BY l.id""").fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/api/lessons/<int:lesson_id>")
def lesson(lesson_id):
    """Approved words in a lesson (learners never see pending words)."""
    rows = db().execute(
        "SELECT w.id, w.english, w.roman, w.mayek, w.audio_file FROM words w "
        "JOIN lesson_words lw ON lw.word_id = w.id "
        "WHERE lw.lesson_id = ? AND w.status = 'approved' ORDER BY w.id",
        (lesson_id,)).fetchall()
    return jsonify([with_audio(r) for r in rows])


@app.get("/api/word-of-the-day")
def word_of_the_day():
    row = db().execute("SELECT english, roman, mayek, audio_file FROM words "
                       "WHERE status = 'approved' ORDER BY RANDOM() LIMIT 1").fetchone()
    if row is None:
        return error("no approved words yet", 404)
    return jsonify(with_audio(row))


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
         (data.get("category") or "general").strip().lower(),
         (data.get("dialect") or "Imphal (standard)").strip()))
    database.link_lesson_words(db())      # e.g. category 'food' joins lesson 'Food'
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
        "SELECT id, english, roman, mayek, category, dialect, audio_file FROM words "
        "WHERE status = ? ORDER BY category, id", (status,)).fetchall()
    return jsonify([with_audio(r) for r in rows])


@app.post("/api/words/<int:word_id>/approve")
def approve(word_id):
    cur = db().execute("UPDATE words SET status = 'approved' WHERE id = ?", (word_id,))
    db().commit()
    if cur.rowcount == 0:
        return error(f"word {word_id} not found", 404)
    return jsonify({"id": word_id, "status": "approved"})


@app.post("/api/words/approve-all")
def approve_all():
    """Approve every pending word in one category, e.g. {"category": "numbers"}."""
    data = request.get_json(silent=True) or {}
    category = str(data.get("category", "")).strip().lower()
    if not category:
        return error("'category' is required")
    cur = db().execute("UPDATE words SET status = 'approved' "
                       "WHERE status = 'pending' AND category = ?", (category,))
    db().commit()
    return jsonify({"category": category, "approved": cur.rowcount})


@app.post("/api/words/<int:word_id>/audio")
def upload_audio(word_id):
    """Save a native-speaker recording as static/audio/<roman>.webm
    and store its path in words.audio_file."""
    row = db().execute("SELECT roman FROM words WHERE id = ?", (word_id,)).fetchone()
    if row is None:
        return error(f"word {word_id} not found", 404)

    f = request.files.get("audio")
    if f is None:
        return error("an 'audio' file is required")
    if not (f.mimetype or "").startswith("audio/"):
        return error("the file must be audio")
    data = f.read()
    if not data:
        return error("the recording is empty")

    # Browsers record WebM (Chrome, Edge, Firefox) or MP4 (Safari).
    ext = ".m4a" if "mp4" in f.mimetype else ".ogg" if "ogg" in f.mimetype else ".webm"
    name = (database.audio_name(row["roman"]) or f"word-{word_id}") + ext

    folder = Path(app.config["AUDIO_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(data)

    audio_file = f"audio/{name}"
    db().execute("UPDATE words SET audio_file = ? WHERE id = ?", (audio_file, word_id))
    db().commit()
    return jsonify({"id": word_id, "audio_file": audio_file, "audio_url": audio_url(audio_file)})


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
    """Words a learner knows, and how many lessons are finished.
    A lesson is done when it has approved words and the learner knows all of them.
    (Added for the web UI; not in Table 5.3 of the report.)"""
    ids = [r[0] for r in db().execute(
        "SELECT word_id FROM progress WHERE user_id = ? AND known = 1", (user_id,))]
    lessons_done = db().execute("""
        SELECT COUNT(*) FROM (
            SELECT lw.lesson_id,
                   COUNT(*) AS total,
                   SUM(p.known = 1) AS known
            FROM lesson_words lw
            JOIN words w ON w.id = lw.word_id AND w.status = 'approved'
            LEFT JOIN progress p ON p.word_id = w.id AND p.user_id = ?
            GROUP BY lw.lesson_id)
        WHERE total > 0 AND known = total""", (user_id,)).fetchone()[0]
    return jsonify({"user_id": user_id, "words_known": len(ids),
                    "known_word_ids": ids, "lessons_done": lessons_done})


if __name__ == "__main__":
    app.run(debug=True)
