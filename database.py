"""database.py - SQLite schema and seed data for the LonBridge prototype.

Five tables (Section 4.4 of the report):
  words, lessons, lesson_words, users, progress

The `status` column in `words` is how elder review works: a word is
'pending' (hidden from learners) until a reviewer sets it to 'approved'.
"""
import sqlite3
from pathlib import Path

from translit import roman_to_mayek

# The database file lives next to this script.
DB_PATH = Path(__file__).with_name("lonbridge.db")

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
# 2. Seed data
# ---------------------------------------------------------------------------
# SAMPLE DATA ONLY. These entries are placeholders for the prototype and
# MUST be checked by native Meiteilon speakers before real use.
# Format: (english, roman, category, status)
SEED = [
    ("hello",     "khurumjari",  "greetings", "approved"),
    ("thank you", "thagatchari", "greetings", "approved"),
    ("water",     "ising",       "nature",    "approved"),
    ("mother",    "ima",         "family",    "pending"),
    ("father",    "ipa",         "family",    "pending"),
    ("house",     "yum",         "home",      "pending"),
    ("fire",      "mei",         "nature",    "pending"),
]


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
    """Create the tables, add the seed data if the database is empty,
    and return an open connection."""
    con = connect(path)
    con.executescript(SCHEMA)

    # Only seed a brand-new (empty) database.
    if con.execute("SELECT COUNT(*) FROM words").fetchone()[0] == 0:
        # Sample words; the mayek column is filled by translit.py.
        for eng, rom, cat, status in SEED:
            con.execute(
                "INSERT INTO words (english, roman, mayek, category, status, audio_file)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (eng, rom, roman_to_mayek(rom), cat, status, f"audio/{rom}.mp3"))

        # One lesson, "Greetings", holding all greetings words.
        lesson_id = con.execute(
            "INSERT INTO lessons (title, level) VALUES ('Greetings', 1)").lastrowid
        con.execute(
            "INSERT INTO lesson_words SELECT ?, id FROM words WHERE category = 'greetings'",
            (lesson_id,))

        # Two demo users.
        con.execute("INSERT INTO users (name, role) VALUES ('Demo Learner', 'learner')")
        con.execute("INSERT INTO users (name, role) VALUES ('Elder Reviewer', 'reviewer')")
        con.commit()
    return con


# Running `python database.py` creates the database once.
if __name__ == "__main__":
    init_db().close()
    print(f"Database ready: {DB_PATH}")
