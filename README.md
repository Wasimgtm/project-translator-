# LonBridge

**A Digital Translator and Language Learning Platform for Tribal Languages**
Working prototype, starting with **Meiteilon (Manipuri)** in **Meetei Mayek** script and Roman spelling.

| | |
|---|---|
| **Student** | MD Wasim Khan |
| **Enrollment / Roll No.** | 2502305004 |
| **Programme** | MCA III Semester (Session 2026–27) |
| **Course** | MCA-305: Project Work-I |
| **Supervisor** | Prof. Sanjoy Das |
| **Department** | Department of Computer Science, Indira Gandhi National Tribal University, Regional Campus Manipur |

---

## About

Tribal languages of Manipur are losing young speakers. Tools like Google Translate can translate
Meiteilon text, but none of them **teaches** the language, uses **native-speaker** knowledge, or
keeps a **community word bank**. LonBridge is designed to do all of these.

This prototype proves the core idea from Chapter 5 of the project report:

- a **dictionary-first translation engine** that never guesses,
- a **rule-based Roman ⇄ Meetei Mayek transliterator**, and
- a **community word bank with elder review**: new words stay hidden until an elder approves them.

> ⚠️ **Sample data only.** The words in this prototype are placeholders and must be verified by
> native Meiteilon speakers before any real use.

## Features

| Screen | What it does |
|---|---|
| **Home** | Greeting in Roman and Meetei Mayek, word of the day, lesson progress bar, quick tiles |
| **Translate** | English → Meiteilon with a *source* badge; swap button for Roman ⇄ Mayek transliteration; speaker button (browser TTS fallback); friendly "Not in word bank yet" message |
| **Learn** | Flip-card flashcards for the *Greetings* lesson; **Again / Got it** saved to the database |
| **Contribute & Review** | Add a word with live Meetei Mayek preview (saved as *pending*); Elder Reviewer list with **Approve** |
| **Progress** | Words known, lessons done, weekly bar chart drawn with CSS |

## Tech stack

| Part | Technology |
|---|---|
| Language | Python 3.10+ (tested on 3.12) |
| Backend | Flask 3 (REST API) |
| Database | SQLite 3 |
| Frontend | HTML, CSS, JavaScript (no frameworks) |
| Font | Noto Sans Meetei Mayek (Google Fonts) |
| Testing | pytest |

## Folder structure

```
lonbridge/
├── app.py               Flask REST API and web page
├── database.py          SQLite schema (5 tables) and sample word bank
├── translator.py        Dictionary-first translation engine with MT hook
├── translit.py          Rule-based Roman <-> Meetei Mayek transliteration
├── test_lonbridge.py    8 unit tests (Table 6.1 of the report)
├── templates/
│   └── index.html       The 5 app screens
├── static/
│   ├── style.css        Design (colours, phone frame, animations)
│   └── app.js           Screen logic, calls the REST API
├── requirements.txt     Python packages
├── run.bat              One-click start (Windows)
├── run.sh               One-click start (macOS / Linux)
├── DEMO.md              3-minute demo script and viva questions
└── README.md
```

## Install and run

### Easiest: one click

- **Windows:** double-click **`run.bat`**
- **macOS / Linux:** run `./run.sh` in a terminal (first time: `chmod +x run.sh`)

The script creates the virtual environment, installs the packages, starts the app and opens
<http://127.0.0.1:5000> in your browser.

### Manual: Windows (PowerShell)

```powershell
python -m venv venv
Set-ExecutionPolicy -Scope Process Bypass     # allows the activate script in this window only
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

### Manual: macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open **<http://127.0.0.1:5000>**. The database file `lonbridge.db` is created automatically
on first run. Delete it to start again with fresh sample data.

## REST API

| Method | Endpoint | Function |
|---|---|---|
| GET | `/api/translate?q=` | Translate English to Meiteilon |
| GET | `/api/transliterate?q=&to=mayek\|roman` | Roman ⇄ Meetei Mayek |
| GET | `/api/lessons/<id>` | Words in a lesson |
| GET | `/api/word-of-the-day` | Random approved word |
| POST | `/api/words` | Add a word (pending review) |
| POST | `/api/words/<id>/approve` | Reviewer approves a word |
| POST | `/api/progress` | Save learner progress |
| GET | `/api/words?status=pending` | Words waiting for review *(added for the UI)* |
| GET | `/api/progress/<user_id>` | Words a learner knows *(added for the UI)* |

Example:

```
GET /api/translate?q=Thank you
{"audio": "audio/thagatchari.mp3", "input": "Thank you",
 "mayek": "ꯊꯒꯠꯆꯔꯤ", "roman": "thagatchari", "source": "dictionary"}

GET /api/translate?q=water computer
{"audio": null, "input": "water computer", "mayek": null,
 "missing": ["computer"], "roman": "ising [computer]", "source": "not found"}
```

## Testing

```bash
python -m pytest -v
```

The 8 tests match Table 6.1 of the report: transliteration, lonsum final, round trip,
dictionary translation, unknown word, elder review, input validation and empty query.
Tests use a temporary database, so your real `lonbridge.db` is never changed.

## Limitations (honest list)

- **Sample data:** only 7 words, not yet verified by native speakers.
- **No machine translation yet:** `mt_model()` is an empty hook, so sentences with unknown
  words are reported as "not found" instead of being translated.
- **No native recordings yet:** audio file paths are stored, but the speaker button uses the
  browser's text-to-speech reading the Roman spelling, clearly labelled "TTS fallback".
- **Transliteration is rule-based:** it covers common spellings; irregular words may need
  manual entry.
- **No login:** anyone can open the reviewer list. Real use needs accounts and roles.
- **Weekly chart** is stored in the browser (the database has no dates yet).

## Future scope

| Phase | Work |
|---|---|
| Phase 1 | Meitei phrasebook, more lessons, native-speaker audio recordings |
| Phase 2 | AI translation with a fine-tuned **IndicTrans2** model plugged into `mt_model()`; speech-to-text and text-to-speech |
| Phase 3 | **Thadou** and **Tangkhul**, built together with their communities |
| Phase 4 | Cross-platform **Flutter** mobile app with offline word packs; school partnerships and an open API |

## References

See Chapter 2 and the References section of the project report (UNESCO, Census of India,
Unicode Meetei Mayek chart U+ABC0–U+ABFF, IndicTrans2 by Gala et al. 2023, Haddow et al. 2022).
