"""translator.py - dictionary-first translation engine (Section 5.3).

Lookup order (as in the proposed design):
  1. clean the text (lower case, no punctuation)
  2. full phrase in the dictionary (approved entries only)
  3. word-by-word dictionary lookup
  4. machine translation model (hook only, not connected in this prototype)
  5. otherwise report the missing words. Never guess: a wrong translation
     is worse than no translation for a learner.
"""
import re

from translit import roman_to_mayek


class Translator:
    def __init__(self, con):
        # An open SQLite connection from database.py
        self.con = con

    # -- Step 1: clean the input ---------------------------------------------
    @staticmethod
    def clean(text: str) -> str:
        """Lower case, remove punctuation (keep letters, digits, spaces and
        apostrophes), and collapse extra spaces."""
        text = re.sub(r"[^\w\s']", "", text.lower())
        return " ".join(text.split())

    # -- Dictionary lookup (approved words only) -----------------------------
    def lookup(self, english: str):
        """Return the approved row for an English word/phrase, or None.
        Pending words are never returned, so learners never see them."""
        return self.con.execute(
            "SELECT * FROM words WHERE english = ? AND status = 'approved'",
            (english,)).fetchone()

    # -- Step 4: machine translation hook ------------------------------------
    def mt_model(self, text: str):
        """Placeholder for an MT model such as IndicTrans2 (Phase 2).
        Returns None for now, so nothing is guessed."""
        return None

    # -- Main entry point -----------------------------------------------------
    def translate(self, text: str) -> dict:
        query = self.clean(text)

        # Step 2: is the whole phrase in the dictionary?
        row = self.lookup(query)
        if row:
            return {"input": text, "roman": row["roman"], "mayek": row["mayek"],
                    "source": "dictionary", "audio": row["audio_file"]}

        # Step 3: look up each word on its own.
        romans, missing = [], []
        for w in query.split():
            r = self.lookup(w)
            if r:
                romans.append(r["roman"])
            else:
                romans.append(f"[{w}]")   # mark the gap in the output
                missing.append(w)

        # Every word was found: join them.
        if not missing:
            roman = " ".join(romans)
            return {"input": text, "roman": roman,
                    "mayek": " ".join(roman_to_mayek(r) for r in romans),
                    "source": "word-by-word", "audio": None}

        # Step 4: some words are missing -> ask the MT model.
        mt = self.mt_model(query)
        if mt:
            return mt

        # Step 5: still not found -> report the missing words, no guessing.
        return {"input": text, "roman": " ".join(romans), "mayek": None,
                "source": "not found", "missing": missing, "audio": None}
