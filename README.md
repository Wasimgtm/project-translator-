# LonBridge

**A Digital Translator and Language Learning Platform for Tribal Languages.**
Working prototype for MCA-305 Project Work-I, Department of Computer Science,
Indira Gandhi National Tribal University, Regional Campus Manipur.

LonBridge translates English to Meiteilon (Manipuri) and shows the result in
both **Meetei Mayek** script and **Roman** spelling. It teaches with
flashcards and keeps a community word bank where every new word stays hidden
until an elder reviewer approves it.

> **Sample data only.** The words in the prototype are placeholders and must
> be checked by native Meiteilon speakers before any real use.

## Features

- **Dictionary-first translation**: full phrase, then word by word, then an
  (empty) machine-translation hook. Unknown words are reported, never guessed.
- **Rule-based transliteration** Roman ⇄ Meetei Mayek (Unicode U+ABC0–U+ABFF),
  with lonsum (final) letters and the apun sign.
- **Elder review**: contributed words are `pending` until approved.
- **Mobile-style web UI**: Home, Translate, Learn (flashcards),
  Contribute & Review, Progress.

## Project structure

| File | Purpose |
|------|---------|
| `translit.py` | Rule-based Roman ⇄ Meetei Mayek transliteration |
| `database.py` | SQLite schema (5 tables) and sample word bank |
| `translator.py` | Dictionary-first translation engine with an MT hook |
| `app.py` | Flask REST API and web page |
| `templates/index.html` | The 5 app screens |
| `static/style.css`, `static/app.js` | UI styling and behaviour |
| `test_lonbridge.py` | 8 unit tests (pytest) |

## How to run (Windows PowerShell)

```powershell
python -m venv venv
Set-ExecutionPolicy -Scope Process Bypass
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>. On macOS/Linux, activate with
`source venv/bin/activate` instead.

Run the tests:

```powershell
python -m pytest -v
```

## REST API

| Method | Endpoint | Function |
|--------|----------|----------|
| GET | `/api/translate?q=` | Translate English to Meiteilon |
| GET | `/api/transliterate?q=&to=mayek\|roman` | Roman ⇄ Meetei Mayek |
| GET | `/api/lessons/<id>` | Words in a lesson |
| GET | `/api/word-of-the-day` | Random approved word |
| POST | `/api/words` | Add a word (pending review) |
| POST | `/api/words/<id>/approve` | Reviewer approves a word |
| POST | `/api/progress` | Save learner progress |
| GET | `/api/words?status=pending` | Words waiting for review (for the UI) |
| GET | `/api/progress/<user_id>` | Words a learner knows (for the UI) |

Example:

```
GET /api/translate?q=Thank you
{"audio": "audio/thagatchari.mp3", "input": "Thank you",
 "mayek": "ꯊꯒꯠꯆꯔꯤ", "roman": "thagatchari", "source": "dictionary"}
```

## Limitations

- Only a few sample words; no machine-translation model connected yet.
- Audio paths are stored but no native recordings exist yet; the speaker
  button uses the browser's text-to-speech as a labelled fallback.
- No login: the reviewer screen is open to anyone (prototype only).

## Future work

Fine-tuned IndicTrans2 translation, speech-to-text and text-to-speech, then
Thadou and Tangkhul with their communities.

## Author

MD Wasim Khan, MCA III Semester. Supervisor: Prof. Sanjoy Das.
