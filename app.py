"""app.py - LonBridge REST API (Flask prototype).

Run locally:  python app.py   (or press F5 in VS Code: "▶ Start LonBridge")
Open:         http://127.0.0.1:5000
Online:       served by wsgi.py (see DEPLOY.md)

Settings (environment variables):
  LONBRIDGE_DEBUG=1    debug mode, ONLY on your own laptop (run.bat, run.sh and
                       VS Code set it). Never on a public server.
  REVIEWER_PIN=...     PIN for approving words and uploading recordings
                       (default "1234" for local use; set a real PIN online)

Endpoints (Table 5.3 of the report):
  GET  /api/translate?q=               Translate English to Meiteilon
  GET  /api/transliterate?q=&to=       Roman <-> Meetei Mayek
  GET  /api/lessons/<id>               Words in a lesson
  GET  /api/word-of-the-day            Random approved word
  POST /api/words                      Add a word (pending review)
  POST /api/words/<id>/approve         Reviewer approves a word        [PIN]
  POST /api/progress                   Save learner progress

Added for the web UI:
  GET  /api/words?status=pending       Words waiting for review
  GET  /api/progress/<user_id>         Words a learner knows, lessons done
  GET  /api/lessons                    All lessons with word counts
  POST /api/words/approve-all          Approve all pending words in a category  [PIN]
  POST /api/words/<id>/audio           Upload a native-speaker recording        [PIN]
  POST /api/reviewer/check             Check a reviewer PIN                     [PIN]
"""
import functools
import hmac
import os
import time
from pathlib import Path

from flask import Flask, jsonify, request, render_template, g
from werkzeug.middleware.proxy_fix import ProxyFix

import database
from translator import Translator
from translit import transliterate, mayek_to_roman

# All paths are based on the folder of this file, so the app works the same
# on a laptop and on a server, whatever the current folder is.
BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__,
            static_folder=str(BASE_DIR / "static"),
            template_folder=str(BASE_DIR / "templates"))
app.json.ensure_ascii = False   # show Meetei Mayek letters as-is, not \uXXXX

# Online, the app runs behind PythonAnywhere's proxy. ProxyFix lets Flask see
# the visitor's real IP address and the real https:// address of the site.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# Recordings are saved in static/audio/ and limited to 1 MB per upload.
app.config["AUDIO_DIR"] = BASE_DIR / "static" / "audio"
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

GITHUB_URL = "https://github.com/Wasimgtm/project-translator-"


# ---------------------------------------------------------------------------
# Database connection: one per request, closed automatically afterwards.
# The database file and its tables are created automatically if missing.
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
    return error("recording is too large (max 1 MB)", 413)


# ---------------------------------------------------------------------------
# Reviewer PIN
# Everyone can translate, learn and add words. Approving words and uploading
# recordings need the reviewer PIN, sent in the "X-Reviewer-PIN" header.
# After 5 wrong PINs from one address, that address must wait 10 minutes,
# so the PIN cannot be guessed by trying every number.
# ---------------------------------------------------------------------------
MAX_WRONG_PINS = 5
LOCK_SECONDS = 10 * 60
_wrong_pins = {}            # visitor IP -> times of recent wrong PINs


def reviewer_pin():
    return os.environ.get("REVIEWER_PIN", "1234")


def reviewer_only(view):
    """Decorator: the request must carry the correct reviewer PIN."""
    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        ip = request.remote_addr or "unknown"
        now = time.time()
        recent = [t for t in _wrong_pins.get(ip, []) if now - t < LOCK_SECONDS]
        if len(recent) >= MAX_WRONG_PINS:
            return error("too many wrong PINs, try again in 10 minutes", 429)

        pin = request.headers.get("X-Reviewer-PIN", "")
        if not pin:
            return error("reviewer PIN required", 401)
        # compare_digest takes the same time for right and wrong PINs
        if not hmac.compare_digest(pin.encode(), reviewer_pin().encode()):
            _wrong_pins[ip] = recent + [now]
            return error("wrong reviewer PIN", 403)

        _wrong_pins.pop(ip, None)
        return view(*args, **kwargs)
    return wrapper


@app.post("/api/reviewer/check")
@reviewer_only
def reviewer_check():
    """Lets the web page check a PIN before using it."""
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Audio helpers
# ---------------------------------------------------------------------------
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


def audio_extension(data: bytes):
    """Check the first bytes of a file ("magic number") to make sure it is
    really audio, whatever its name says. Returns the file extension, or None."""
    if data[:4] == b"\x1aE\xdf\xa3":
        return ".webm"                                   # Chrome, Edge, Firefox
    if data[:4] == b"OggS":
        return ".ogg"
    if data[4:8] == b"ftyp":
        return ".m4a"                                    # Safari (MP4 audio)
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return ".wav"
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return ".mp3"
    return None


# ---------------------------------------------------------------------------
# Web page
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template("index.html", github_url=GITHUB_URL)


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
    english = str(data["english"]).strip().lower()
    roman = str(data["roman"]).strip().lower()
    if len(english) > 100 or len(roman) > 100:
        return error("words must be at most 100 characters")
    cur = db().execute(
        "INSERT INTO words (english, roman, mayek, category, dialect, status)"
        " VALUES (?, ?, ?, ?, ?, 'pending')",
        (english, roman, transliterate(roman),
         str(data.get("category") or "general").strip().lower()[:40],
         str(data.get("dialect") or "Imphal (standard)").strip()[:60]))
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
@reviewer_only
def approve(word_id):
    cur = db().execute("UPDATE words SET status = 'approved' WHERE id = ?", (word_id,))
    db().commit()
    if cur.rowcount == 0:
        return error(f"word {word_id} not found", 404)
    return jsonify({"id": word_id, "status": "approved"})


@app.post("/api/words/approve-all")
@reviewer_only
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
@reviewer_only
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
        return error("only audio files are allowed")
    data = f.read()
    if not data:
        return error("the recording is empty")
    ext = audio_extension(data)
    if ext is None:
        return error("only audio files are allowed (WebM, Ogg, MP4/M4A, WAV or MP3)")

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
    try:
        user_id, word_id, known = int(d["user_id"]), int(d["word_id"]), int(d.get("known", 1))
    except (TypeError, ValueError):
        return error("'user_id', 'word_id' and 'known' must be numbers")
    db().execute("INSERT OR REPLACE INTO progress VALUES (?, ?, ?)", (user_id, word_id, known))
    db().commit()
    n = db().execute("SELECT COUNT(*) FROM progress WHERE user_id = ? AND known = 1",
                     (user_id,)).fetchone()[0]
    return jsonify({"user_id": user_id, "words_known": n})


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
    database.init_db().close()                       # create the database on first start
    debug = os.environ.get("LONBRIDGE_DEBUG") == "1"  # only on your own laptop
    app.run(debug=debug)
