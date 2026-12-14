"""test_lonbridge.py - unit tests.

TC1-TC8 match Table 6.1 of the report. TC9-TC12 test the word list CSV,
lessons, audio recordings and "approve all".

Run:  python -m pytest -v
"""
import io

import pytest

import database
from app import app
from translit import roman_to_mayek, mayek_to_roman, transliterate

NGOU_LONSUM = "ꯡ"


# ---------------------------------------------------------------------------
# TC1-TC3: transliteration (no database needed)
# ---------------------------------------------------------------------------

def test_translit_hello():
    """TC1: khurumjari -> ꯈꯨꯔꯨꯝꯖꯔꯤ"""
    assert roman_to_mayek("khurumjari") == (
        "ꯈꯨꯔꯨꯝꯖꯔꯤ")


def test_translit_lonsum_final():
    """TC2: 'ising' ends with NGOU LONSUM (final ng)."""
    assert roman_to_mayek("ising").endswith(NGOU_LONSUM)


def test_round_trip():
    """TC3: Roman -> Mayek -> Roman gives back the same word."""
    for w in ["khurumjari", "thagatchari", "ising", "ima"]:
        assert mayek_to_roman(roman_to_mayek(w)) == w


# ---------------------------------------------------------------------------
# Test client with a TEMPORARY database, so the real lonbridge.db is untouched
# ---------------------------------------------------------------------------

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setitem(app.config, "AUDIO_DIR", tmp_path / "audio")   # not static/audio
    app.config["TESTING"] = True
    return app.test_client()


# ---------------------------------------------------------------------------
# TC4-TC8: API
# ---------------------------------------------------------------------------

def test_translate_dictionary(client):
    """TC4: 'Thank you!' comes from the dictionary (punctuation removed)."""
    r = client.get("/api/translate?q=Thank you!").get_json()
    assert r["roman"] == "thagatchari" and r["source"] == "dictionary"


def test_translate_unknown_word(client):
    """TC5: an unknown word is reported as missing, never guessed."""
    r = client.get("/api/translate?q=computer").get_json()
    assert r["source"] == "not found" and r["missing"] == ["computer"]


def test_pending_word_hidden_until_approved(client):
    """TC6: 'mother' is pending (hidden), then 'ima' after elder approval."""
    assert client.get("/api/translate?q=mother").get_json()["source"] == "not found"

    pending = client.get("/api/words?status=pending").get_json()
    mother_id = next(w["id"] for w in pending if w["english"] == "mother")
    assert client.post(f"/api/words/{mother_id}/approve").status_code == 200

    assert client.get("/api/translate?q=mother").get_json()["roman"] == "ima"


def test_contribute_requires_fields(client):
    """TC7: adding a word without 'roman' is rejected with HTTP 400."""
    assert client.post("/api/words", json={"english": "rice"}).status_code == 400


def test_empty_query(client):
    """TC8: an empty query is rejected with HTTP 400."""
    assert client.get("/api/translate?q=").status_code == 400


# ---------------------------------------------------------------------------
# TC9-TC12: word list CSV, lessons, audio recordings, approve all
# ---------------------------------------------------------------------------

ORIGINAL_7 = [
    ("hello", "khurumjari", "greetings", "approved"),
    ("thank you", "thagatchari", "greetings", "approved"),
    ("water", "ising", "nature", "approved"),
    ("mother", "ima", "family", "pending"),
    ("father", "ipa", "family", "pending"),
    ("house", "yum", "home", "pending"),
    ("fire", "mei", "nature", "pending"),
]


def test_csv_words_loaded(client):
    """TC9: every word in data/words.csv is loaded, the 7 original words are
    unchanged, every new word is pending, and mayek comes from translit.py."""
    client.get("/api/word-of-the-day")                   # creates the database
    csv_rows = database.read_words_csv()
    con = database.connect(database.DB_PATH)
    rows = con.execute("SELECT english, roman, mayek, category, status FROM words ORDER BY id").fetchall()
    con.close()

    assert len(rows) == len(csv_rows) > 40
    assert [(r["english"], r["roman"], r["category"], r["status"]) for r in rows[:7]] == ORIGINAL_7
    assert all(r["status"] == "pending" for r in rows[7:])
    assert all(r["mayek"] == transliterate(r["roman"]) for r in rows)


def test_lesson_list(client):
    """TC10: lessons exist for each category; Greetings is lesson 1 and
    only approved words are counted as learnable."""
    lessons = client.get("/api/lessons").get_json()
    titles = [l["title"] for l in lessons]
    for t in ("Greetings", "Family", "Numbers", "Food", "Nature"):
        assert t in titles
    greetings = lessons[0]
    assert greetings["id"] == 1 and greetings["title"] == "Greetings"
    assert greetings["words"] == 2 and greetings["pending"] >= 1
    numbers = next(l for l in lessons if l["title"] == "Numbers")
    assert numbers["words"] == 0 and numbers["pending"] == 10


def test_audio_upload(client):
    """TC11: uploading a recording saves the file and stores its path;
    translate then returns the recording's URL."""
    fake = b"\x1aE\xdf\xa3 fake webm audio"
    r = client.post("/api/words/1/audio", content_type="multipart/form-data",
                    data={"audio": (io.BytesIO(fake), "recording.webm", "audio/webm")})
    assert r.status_code == 200
    body = r.get_json()
    assert body["audio_file"] == "audio/khurumjari.webm"

    saved = app.config["AUDIO_DIR"] / "khurumjari.webm"
    assert saved.read_bytes() == fake

    t = client.get("/api/translate?q=hello").get_json()
    assert t["audio"] == "audio/khurumjari.webm"
    assert t["audio_url"].startswith("/static/audio/khurumjari.webm")

    # Bad requests: unknown word, no file
    assert client.post("/api/words/9999/audio", content_type="multipart/form-data",
                       data={"audio": (io.BytesIO(fake), "r.webm", "audio/webm")}).status_code == 404
    assert client.post("/api/words/1/audio").status_code == 400


def test_approve_all_in_category(client):
    """TC12: "Approve all" approves every pending word of one category only."""
    r = client.post("/api/words/approve-all", json={"category": "numbers"}).get_json()
    assert r["approved"] == 10
    assert client.get("/api/translate?q=five").get_json()["roman"] == "manga"
    assert client.get("/api/translate?q=fish").get_json()["source"] == "not found"   # food: still pending
    numbers = next(l for l in client.get("/api/lessons").get_json() if l["title"] == "Numbers")
    assert numbers["words"] == 10 and numbers["pending"] == 0
    assert client.post("/api/words/approve-all", json={}).status_code == 400
