"""test_lonbridge.py - unit tests.

TC1-TC8 match Table 6.1 of the report. TC9-TC12 test the word list CSV,
lessons, audio recordings and "approve all". TC13-TC15 test the safety
features for the online version (reviewer PIN, audio checks, paths, debug).

Run:  python -m pytest -v
"""
import io

import pytest

import app as app_module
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

PIN = "4321"                              # test reviewer PIN
REVIEWER = {"X-Reviewer-PIN": PIN}        # header sent by reviewers


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setitem(app.config, "AUDIO_DIR", tmp_path / "audio")   # not static/audio
    monkeypatch.setenv("REVIEWER_PIN", PIN)
    app_module._wrong_pins.clear()                                     # fresh PIN lock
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
    assert client.post(f"/api/words/{mother_id}/approve", headers=REVIEWER).status_code == 200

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
    r = client.post("/api/words/1/audio", content_type="multipart/form-data", headers=REVIEWER,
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
    assert client.post("/api/words/9999/audio", content_type="multipart/form-data", headers=REVIEWER,
                       data={"audio": (io.BytesIO(fake), "r.webm", "audio/webm")}).status_code == 404
    assert client.post("/api/words/1/audio", headers=REVIEWER).status_code == 400


def test_approve_all_in_category(client):
    """TC12: "Approve all" approves every pending word of one category only."""
    r = client.post("/api/words/approve-all", json={"category": "numbers"}, headers=REVIEWER).get_json()
    assert r["approved"] == 10
    assert client.get("/api/translate?q=five").get_json()["roman"] == "manga"
    assert client.get("/api/translate?q=fish").get_json()["source"] == "not found"   # food: still pending
    numbers = next(l for l in client.get("/api/lessons").get_json() if l["title"] == "Numbers")
    assert numbers["words"] == 10 and numbers["pending"] == 0
    assert client.post("/api/words/approve-all", json={}, headers=REVIEWER).status_code == 400


# ---------------------------------------------------------------------------
# TC13-TC15: safety for the online version
# ---------------------------------------------------------------------------

def test_reviewer_pin_required(client):
    """TC13: approving needs the reviewer PIN; everyone can still add words.
    After 5 wrong PINs the address is locked for 10 minutes."""
    assert client.post("/api/words", json={"english": "cat", "roman": "houdong"}).status_code == 201
    assert client.post("/api/words/4/approve").status_code == 401                       # no PIN
    assert client.post("/api/words/4/approve", headers={"X-Reviewer-PIN": "0000"}).status_code == 403
    assert client.post("/api/words/approve-all", json={"category": "food"}).status_code == 401
    assert client.post("/api/reviewer/check", headers=REVIEWER).status_code == 200
    assert client.post("/api/words/4/approve", headers=REVIEWER).status_code == 200

    for _ in range(5):                                                                  # guessing
        client.post("/api/reviewer/check", headers={"X-Reviewer-PIN": "9999"})
    assert client.post("/api/reviewer/check", headers=REVIEWER).status_code == 429       # locked


def test_audio_upload_only_real_audio(client):
    """TC14: uploads need the PIN, must really be audio, and at most 1 MB."""
    webm = b"\x1aE\xdf\xa3" + b"\0" * 100
    def upload(data, mimetype="audio/webm", headers=REVIEWER):
        return client.post("/api/words/1/audio", content_type="multipart/form-data", headers=headers,
                           data={"audio": (io.BytesIO(data), "r.webm", mimetype)}).status_code

    assert upload(webm, headers={}) == 401                                  # no PIN
    assert upload(b"<script>alert(1)</script>", "audio/webm") == 400        # not audio inside
    assert upload(webm, "text/html") == 400                                 # wrong type
    assert upload(b"\x1aE\xdf\xa3" + b"\0" * (1024 * 1024 + 1)) == 413      # over 1 MB
    assert upload(b"OggS" + b"\0" * 50, "audio/ogg") == 200                 # Ogg is fine
    assert (app.config["AUDIO_DIR"] / "khurumjari.ogg").is_file()


def test_paths_are_absolute_and_debug_off():
    """TC15: file paths do not depend on the current folder, and debug mode is off
    unless LONBRIDGE_DEBUG=1 is set (only on the developer's laptop)."""
    from pathlib import Path
    here = Path(__file__).resolve().parent
    assert database.DB_PATH.is_absolute() and database.DB_PATH.parent == here
    assert database.WORDS_CSV.is_absolute() and database.WORDS_CSV.is_file()
    assert Path(app.static_folder).is_absolute() and Path(app.template_folder).is_absolute()
    assert app.debug is False
