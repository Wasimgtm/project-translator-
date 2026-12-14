"""test_lonbridge.py - unit tests matching Table 6.1 of the report.

Run:  python -m pytest -v
"""
import pytest

import database
from app import app
from translit import roman_to_mayek, mayek_to_roman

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
