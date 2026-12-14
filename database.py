"""database.py - SQLite schema and seed data for the LonBridge prototype.

Five tables (Section 4.4 of the report):
  words, lessons, lesson_words, users, progress

The `status` column in `words` is how elder review works: a word is
'pending' (hidden from learners) until a reviewer sets it to 'approved'.

Words are loaded from data/words.csv. To add words, edit that file and
restart the app: rows that are not yet in the database are added.
"""
import csv
import re
import sqlite3
from pathlib import Path

from translit import transliterate

# All paths are absolute, based on the folder of this file, so they work on a
# server whatever the current folder is.
BASE_DIR = Path(__file__).resolve().parent

# The database file lives next to this script. It is created automatically.
DB_PATH = BASE_DIR / "lonbridge.db"

# Word list (sample data, must be verified by native speakers).
WORDS_CSV = BASE_DIR / "data" / "words.csv"

# One lesson per category, in this order. "Greetings" stays lesson 1.
LESSONS = [
    ("Greetings", 1), ("Family", 1), ("Numbers", 1), ("Food", 1), ("Nature", 1),
    ("Body", 2), ("Colours", 2), ("Phrases", 2),
]

# ---------------------------------------------------------------------------
# 1. Table definitions
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS words (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    english     TEXT NOT NULL,                      -- English word or phrase
    roman       TEXT NOT NULL,                      -- Meiteilon, Roman spelling
    mayek       TEXT NOT NULL,                      -- Meiteilon, Meetei Mayek
    category    TEXT DEFAULT 'general',             -- greetings, family, ...
    dialect     TEXT DEFAULT 'Imphal (standard)',   -- dialect or village tag
    audio_file  TEXT,                               -- native-speaker recording
    status      TEXT DEFAULT 'pending'              -- pending / approved
                CHECK (status IN ('pending', 'approved'))
);
CREATE TABLE IF NOT EXISTS lessons (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    title  TEXT NOT NULL,
    level  INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS lesson_words (           -- links words to lessons
    lesson_id  INTEGER REFERENCES lessons(id),
    word_id    INTEGER REFERENCES words(id)
);
CREATE TABLE IF NOT EXISTS users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    role  TEXT DEFAULT 'learner'                    -- learner / contributor / reviewer
);
CREATE TABLE IF NOT EXISTS progress (               -- what each learner knows
    user_id  INTEGER REFERENCES users(id),
    word_id  INTEGER REFERENCES words(id),
    known    INTEGER DEFAULT 0,
    PRIMARY KEY (user_id, word_id)
);
"""


# ---------------------------------------------------------------------------
# 2. Helpers
# ---------------------------------------------------------------------------
def audio_name(roman: str) -> str:
    """Safe file name for a recording: 'nangi ming kari' -> 'nangi-ming-kari'."""
    return re.sub(r"[^a-z0-9]+", "-", roman.lower()).strip("-")


def read_words_csv(path=None):
    """Read data/words.csv and return a list of dicts.
    Lines starting with '#' are comments and are skipped."""
    path = Path(path or WORDS_CSV)
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    rows = []
    for r in csv.DictReader(lines):
        english = (r.get("english") or "").strip().lower()
        roman = (r.get("roman") or "").strip().lower()
        if not english or not roman:
            continue                                   # skip incomplete rows
        status = (r.get("status") or "pending").strip().lower()
        rows.append({
            "english": english,
            "roman": roman,
            "category": (r.get("category") or "general").strip().lower(),
            "dialect": (r.get("dialect") or "Imphal (standard)").strip(),
            "status": status if status in ("pending", "approved") else "pending",
        })
    return rows


def link_lesson_words(con):
    """Put every word into the lesson whose title matches its category
    (e.g. category 'food' -> lesson 'Food'). Safe to run many times."""
    con.execute("""
        INSERT INTO lesson_words (lesson_id, word_id)
        SELECT l.id, w.id FROM lessons l
        JOIN words w ON w.category = LOWER(l.title)
        WHERE NOT EXISTS (SELECT 1 FROM lesson_words lw
                          WHERE lw.lesson_id = l.id AND lw.word_id = w.id)""")


# Remember which (database, CSV version) pairs are already synced, so the
# CSV is read only once per change instead of on every request.
_synced = set()


def sync_words_from_csv(con, db_key):
    """Add CSV words that are not in the database yet, create missing
    lessons, and link words to lessons."""
    csv_version = WORDS_CSV.stat().st_mtime_ns if WORDS_CSV.exists() else 0
    has_words = con.execute("SELECT 1 FROM words LIMIT 1").fetchone()
    if (db_key, csv_version) in _synced and has_words:
        return

    # Lessons (in order, so "Greetings" is lesson 1 in a new database)
    for title, level in LESSONS:
        if not con.execute("SELECT 1 FROM lessons WHERE title = ?", (title,)).fetchone():
            con.execute("INSERT INTO lessons (title, level) VALUES (?, ?)", (title, level))

    # Words: the mayek column is filled by translit.py
    if WORDS_CSV.exists():
        for w in read_words_csv():
            exists = con.execute("SELECT 1 FROM words WHERE english = ? AND roman = ?",
                                 (w["english"], w["roman"])).fetchone()
            if not exists:
                con.execute(
                    "INSERT INTO words (english, roman, mayek, category, dialect, status, audio_file)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (w["english"], w["roman"], transliterate(w["roman"]), w["category"],
                     w["dialect"], w["status"], f"audio/{audio_name(w['roman'])}.mp3"))

    link_lesson_words(con)
    con.commit()
    _synced.add((db_key, csv_version))


# ---------------------------------------------------------------------------
# 3. Connection and set-up
# ---------------------------------------------------------------------------
def connect(path=None):
    """Open the database. Rows can be read by column name: row["roman"]."""
    con = sqlite3.connect(path or DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db(path=None):
    """Create the tables, load words and lessons, and return an open connection."""
    path = Path(path or DB_PATH)
    con = connect(path)
    con.executescript(SCHEMA)

    # Two demo users, only in a brand-new database
    if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        con.execute("INSERT INTO users (name, role) VALUES ('Demo Learner', 'learner')")
        con.execute("INSERT INTO users (name, role) VALUES ('Elder Reviewer', 'reviewer')")
        con.commit()

    sync_words_from_csv(con, str(path.resolve()))
    return con


# Running `python database.py` creates the database once.
if __name__ == "__main__":
    con = init_db()
    n = con.execute("SELECT COUNT(*) FROM words").fetchone()[0]
    con.close()
    print(f"Database ready: {DB_PATH} ({n} words)")
