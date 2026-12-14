"""translit.py - Roman <-> Meetei Mayek transliteration for LonBridge.

Rule-based (Section 5.2 of the project report). Meetei Mayek is an abugida:
  * every consonant letter carries a built-in "a" sound,
  * other vowels are added to a consonant as vowel signs,
  * a consonant that closes a syllable uses a special final form (lonsum),
  * a consonant with no lonsum form that closes a syllable takes the apun sign.

All letters come from the Unicode block U+ABC0 to U+ABFF. They are written as
\\uXXXX codes so the file works even on computers without a Meetei Mayek font.
"""

# ---------------------------------------------------------------------------
# 1. Letter tables
# ---------------------------------------------------------------------------

# Consonant letters: Roman spelling -> Meetei Mayek letter.
CONSONANTS = {
    # two-letter consonants (must be matched before their one-letter parts)
    "kh": "ꯈ",  # KHOU
    "ng": "ꯉ",  # NGOU
    "ch": "ꯆ",  # CHIL
    "th": "ꯊ",  # THOU
    "ph": "ꯐ",  # PHAM
    "gh": "ꯘ",  # GHOU
    "jh": "ꯓ",  # JHAM
    "dh": "ꯙ",  # DHOU
    "bh": "ꯚ",  # BHAM
    # one-letter consonants
    "k": "ꯀ",   # KOK
    "s": "ꯁ",   # SAM
    "l": "ꯂ",   # LAI
    "m": "ꯃ",   # MIT
    "p": "ꯄ",   # PA
    "n": "ꯅ",   # NA
    "t": "ꯇ",   # TIL
    "w": "ꯋ",   # WAI
    "y": "ꯌ",   # YANG
    "h": "ꯍ",   # HUK
    "g": "ꯒ",   # GOK
    "r": "ꯔ",   # RAI
    "b": "ꯕ",   # BA
    "j": "ꯖ",   # JIL
    "d": "ꯗ",   # DIL
}

# Lonsum letters: the final form of a consonant that closes a syllable.
# Only these seven consonants have one.
LONSUM = {
    "k": "ꯛ",   # KOK LONSUM
    "l": "ꯜ",   # LAI LONSUM
    "m": "ꯝ",   # MIT LONSUM
    "p": "ꯞ",   # PA LONSUM
    "n": "ꯟ",   # NA LONSUM
    "t": "ꯠ",   # TIL LONSUM
    "ng": "ꯡ",  # NGOU LONSUM
}

# Vowel signs that attach to a consonant. "a" is the built-in sound, so it
# adds nothing (empty string).
VOWEL_SIGN = {
    "aa": "ꯥ",  # ANAP
    "ei": "ꯩ",  # CHEINAP
    "ou": "ꯧ",  # SOUNAP
    "a": "",         # inherent vowel: no sign
    "e": "ꯦ",   # YENAP
    "i": "ꯤ",   # INAP
    "o": "ꯣ",   # ONAP
    "u": "ꯨ",   # UNAP
}

# Independent vowel letters, used when a syllable starts with a vowel.
INDEPENDENT = {
    "a": "ꯑ",   # ATIYA
    "i": "ꯏ",   # I
    "u": "ꯎ",   # UN
}

ATIYA = "ꯑ"  # vowel carrier: other initial vowels are ATIYA + vowel sign
APUN = "꯭"   # APUN IYEK: joins a consonant to the next consonant

# Search keys sorted longest first, so "kh" is tried before "k",
# and "aa" / "ei" / "ou" before "a" / "e" / "o".
C_KEYS = sorted(CONSONANTS, key=len, reverse=True)
V_KEYS = sorted(VOWEL_SIGN, key=len, reverse=True)


# ---------------------------------------------------------------------------
# 2. Helper
# ---------------------------------------------------------------------------

def _match(text, i, keys):
    """Return the first key that appears in `text` at position `i`, or None.

    Because `keys` is sorted longest first, this gives the longest match.
    """
    for k in keys:
        if text.startswith(k, i):
            return k
    return None


# ---------------------------------------------------------------------------
# 3. Roman -> Meetei Mayek
# ---------------------------------------------------------------------------

def roman_to_mayek(word: str) -> str:
    """Convert one Roman-spelled Meiteilon word to Meetei Mayek.

    Example: "khurumjari" is read as kh-u, r-u, m, j-a, r-i.
    """
    w, i, out = word.lower().strip(), 0, []

    # Read the word from left to right.
    while i < len(w):

        # Rule 1: try to match a consonant (longest first).
        c = _match(w, i, C_KEYS)
        if c:
            i += len(c)
            v = _match(w, i, V_KEYS)

            if v is not None:
                # Rule 2: consonant + vowel -> letter + vowel sign
                # ("a" adds no sign).
                out.append(CONSONANTS[c] + VOWEL_SIGN[v])
                i += len(v)
            elif c in LONSUM:
                # Rule 3: no vowel follows, so the consonant closes the
                # syllable -> use its lonsum (final) form.
                out.append(LONSUM[c])
            else:
                # Rule 4: no lonsum form exists -> letter + apun sign.
                out.append(CONSONANTS[c] + APUN)
            continue

        # Rule 5: a vowel at the start of a syllable is an independent vowel
        # letter (a, i, u), or ATIYA + vowel sign for the other vowels.
        v = _match(w, i, V_KEYS)
        if v:
            out.append(INDEPENDENT.get(v, ATIYA + VOWEL_SIGN[v]))
            i += len(v)
            continue

        # Anything else (digit, punctuation, unknown letter) is kept as it is.
        out.append(w[i])
        i += 1

    return "".join(out)


def transliterate(text: str) -> str:
    """Convert a whole sentence, one word at a time."""
    return " ".join(roman_to_mayek(t) for t in text.split())


# ---------------------------------------------------------------------------
# 4. Meetei Mayek -> Roman (reverse direction)
# ---------------------------------------------------------------------------

# Reverse lookup tables: Mayek letter -> Roman spelling.
_REV = {v: k for k, v in CONSONANTS.items()}          # consonant letters
_REV.update({v: k for k, v in LONSUM.items()})        # lonsum letters
_SIGNS = {v: k for k, v in VOWEL_SIGN.items() if v}   # vowel signs (not "a")
_INDEP = {v: k for k, v in INDEPENDENT.items()}       # independent vowels


def mayek_to_roman(text: str) -> str:
    """Convert Meetei Mayek text back to Roman spelling."""
    out, chars = [], list(text)

    for idx, ch in enumerate(chars):
        # Look one character ahead to decide whether a vowel sign follows.
        nxt = chars[idx + 1] if idx + 1 < len(chars) else ""

        if ch == ATIYA and nxt in _SIGNS:
            # ATIYA is only a carrier here: the vowel sign after it gives
            # the sound (e.g. ATIYA + YENAP = "e").
            continue
        elif ch in _INDEP:
            # Independent vowel letter: a, i or u.
            out.append(_INDEP[ch])
        elif ch in _SIGNS:
            # Vowel sign: write its vowel.
            out.append(_SIGNS[ch])
        elif ch == APUN:
            # Apun only joins consonants; it has no sound of its own.
            continue
        elif ch in LONSUM.values():
            # Lonsum letter: a final consonant with no vowel.
            out.append(_REV[ch])
        elif ch in CONSONANTS.values():
            # Normal consonant letter.
            out.append(_REV[ch])
            # No vowel sign or apun after it -> it keeps its built-in "a".
            if nxt not in _SIGNS and nxt != APUN:
                out.append("a")
        else:
            # Space, digit or punctuation: keep as it is.
            out.append(ch)

    return "".join(out)
