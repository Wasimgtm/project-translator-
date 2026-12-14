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

**Try it online:** `https://YOURNAME.pythonanywhere.com` (replace with the real link after
deployment, see [DEPLOY.md](DEPLOY.md)).

---

## About

Tribal languages of Manipur are losing young speakers. Tools like Google Translate can translate
Meiteilon text, but none of them **teaches** the language, uses **native-speaker** voices, or
keeps a **community word bank**. LonBridge is designed to do all of these.

This prototype proves the core idea from Chapter 5 of the project report:

- a **dictionary-first translation engine** that never guesses,
- a **rule-based Roman ⇄ Meetei Mayek transliterator**,
- a **community word bank with elder review**: new words stay hidden until an elder approves them, and
- **native-speaker recordings** made in the browser, with text-to-speech only as a labelled fallback.

> ⚠️ **Sample data only.** The words in `data/words.csv` are placeholders and must be verified by
> native Meiteilon speakers. Every word except the first three starts as *pending*.

## Features

| Screen | What it does |
|---|---|
| **Home** | Greeting in Roman and Meetei Mayek, word of the day, progress bar of the current lesson, quick tiles |
| **Translate** | English → Meiteilon with a *source* badge; swap button for Roman ⇄ Mayek transliteration; speaker plays the **native recording** (green badge) or browser TTS (orange "TTS fallback" badge); friendly "Not in word bank yet" message |
| **Learn** | Lesson dropdown (Greetings, Family, Numbers, Food, Nature, Body, Colours, Phrases); flip-card flashcards; **Again / Got it** saved to the database with a short "ding"; **🎧 Listen** list of all words with recordings |
| **Contribute & Review** | Add a word with live Meetei Mayek preview and **🎤 Record pronunciation** (up to 5 s); Elder Reviewer list grouped by category, with ▶ play, **Approve** and **Approve all in this category** (🔒 reviewer PIN) |
| **Progress** | Words known, lessons done, weekly bar chart drawn with CSS |
| **About** (ⓘ, top right) | Project, student and supervisor, "How to use", GitHub link and a **QR code** of the site's own link, drawn in the browser by `static/qr.js` |

### Reviewer PIN

Everyone can translate, learn and add words. **Approving words and uploading recordings need the
reviewer PIN.** The app asks for it once in a small box and remembers it until the browser tab is
closed. The PIN is read from the environment variable `REVIEWER_PIN`: on your laptop the default is
**`1234`**; online you set your own PIN in the WSGI file (DEPLOY.md, step 7). After 5 wrong PINs, the
same address must wait 10 minutes.

## Tech stack

| Part | Technology |
|---|---|
| Language | Python 3.10+ (tested on 3.12) |
| Backend | Flask 3 (REST API) |
| Database | SQLite 3 |
| Frontend | HTML, CSS, JavaScript (no frameworks) |
| Audio | MediaRecorder (recording), Web Audio API (tap sound), Web Speech API (TTS fallback) |
| Font | Noto Sans Meetei Mayek (Google Fonts) |
| Testing | pytest |

## Folder structure

```
lonbridge/
├── app.py               Flask REST API and web page
├── database.py          SQLite schema (5 tables); loads words and lessons from data/words.csv
├── translator.py        Dictionary-first translation engine with MT hook
├── translit.py          Rule-based Roman <-> Meetei Mayek transliteration
├── wsgi.py              Entry point for the web server (PythonAnywhere)
├── test_lonbridge.py    15 unit tests (8 from Table 6.1 of the report + 7 new)
├── data/
│   └── words.csv        The word list (sample data); edit it to add words
├── templates/
│   └── index.html       The 5 app screens + About, link-preview tags
├── static/
│   ├── style.css        Design (colours, phone frame, animations)
│   ├── app.js           Screen logic, recording, sounds, reviewer PIN; calls the REST API
│   ├── qr.js            Small QR code generator (no outside service)
│   ├── icons/           Favicon, phone icon and the WhatsApp preview picture
│   └── audio/           Native-speaker recordings (not uploaded to GitHub)
├── .vscode/             F5 start button, tasks, interpreter and test settings
├── requirements.txt     Python packages (exact versions)
├── run.bat / run.sh     One-click start (Windows / macOS-Linux)
├── DEPLOY.md            Put the app online on PythonAnywhere (free)
├── DEMO.md              Demo script and viva questions
└── README.md
```

## Install and run

### Easiest in VS Code: press F5

1. In VS Code choose **File → Open Folder…** and open the **`lonbridge`** folder itself
   (not its parent folder).
2. Click the **Run and Debug** icon in the left Activity Bar (the ▶ triangle with a small bug), or press
   `Ctrl+Shift+D`.
3. At the top of that panel, **"▶ Start LonBridge"** is selected. Click the green **▶** next to it,
   or simply press **F5**.
4. The app starts in the terminal and your browser opens <http://127.0.0.1:5000> automatically.
   Stop it with the red ■ square in the toolbar at the top (or `Shift+F5`).

The first time, VS Code may ask you to install the **Python** and **Python Debugger** extensions:
click *Install*. The venv must exist first (run `run.bat` once, or the manual steps below).
On macOS/Linux, choose `venv/bin/python` once with **Python: Select Interpreter**.

**Tasks:** *Terminal → Run Task…* → **Run LonBridge** or **Run Tests (pytest)**.
The tests also appear in the **Testing** panel (flask icon).

### One click without VS Code

- **Windows:** double-click **`run.bat`**
- **macOS / Linux:** run `./run.sh` in a terminal (first time: `chmod +x run.sh`)

The script creates the virtual environment, installs the packages, starts the app and opens
<http://127.0.0.1:5000>.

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

The database file `lonbridge.db` is created automatically. Delete it to start again with fresh
sample data (recordings in `static/audio/` are kept).

`run.bat`, `run.sh` and VS Code set `LONBRIDGE_DEBUG=1`, which turns on Flask's debug mode (automatic
reload, detailed errors). Without it, debug mode is off; that is how it runs online.

### Put it online

See **[DEPLOY.md](DEPLOY.md)**: click-by-click steps for a free PythonAnywhere site at
`https://YOURNAME.pythonanywhere.com`.

## Adding words (edit `data/words.csv`)

Open `data/words.csv` in VS Code or Excel and add one row per word:

```
english,roman,category,dialect,status
cat,houdong,nature,Imphal (standard),pending
```

| Column | Meaning |
|---|---|
| `english` | English word or phrase (lower case) |
| `roman` | Meiteilon in Roman spelling. The Meetei Mayek is generated automatically by `translit.py` |
| `category` | `greetings`, `family`, `numbers`, `food`, `nature`, `body`, `colours` or `phrases`: the word joins the lesson with that name |
| `dialect` | Dialect or village, e.g. `Imphal (standard)` |
| `status` | Always `pending` for new words, so an elder reviews them first |

Save the file and **restart the app**: new rows are added to the database (existing words are not
changed). Lines starting with `#` are comments. If you save from Excel, keep the format
*CSV UTF-8*. Words can also be added in the app on the **Contribute** screen.

## Recording a pronunciation

1. Open **Contribute**, type the English word and the Roman spelling.
2. Click **🎤 Record pronunciation**. Allow microphone access the first time.
3. Say the word clearly. Recording stops by itself after 5 seconds (or click **■ Stop**).
4. Play it back with the small player. Click **Record again** or **Remove** if needed.
5. Click **Submit for review**. The word and its recording are saved as *pending*.
6. The elder can press **▶** in the review list to hear it, then **Approve**.

Uploading the recording needs the reviewer PIN (step 5 asks for it). Without the PIN the word is
still saved, only without the recording. Uploads are limited to **1 MB** and must really be audio
(WebM, Ogg, MP4/M4A, WAV or MP3: the server checks the first bytes of the file, not only its name).

The file is saved as `static/audio/<roman>.webm` (`.m4a` on Safari) and its path is stored in
`words.audio_file`. Translate and Learn then play it with a green **Native recording** badge.
Recording works on `http://127.0.0.1:5000` and on the online `https://` link in Chrome, Edge,
Firefox and Safari (browsers only allow the microphone on `localhost` or HTTPS). The browser asks
for permission the first time. Recordings are personal data, so `.gitignore` keeps them off GitHub.

## REST API

| Method | Endpoint | Function |
|---|---|---|
| GET | `/api/translate?q=` | Translate English to Meiteilon |
| GET | `/api/transliterate?q=&to=mayek\|roman` | Roman ⇄ Meetei Mayek |
| GET | `/api/lessons/<id>` | Words in a lesson |
| GET | `/api/word-of-the-day` | Random approved word |
| POST | `/api/words` | Add a word (pending review) |
| POST | `/api/words/<id>/approve` | Reviewer approves a word 🔒 |
| POST | `/api/progress` | Save learner progress |
| GET | `/api/lessons` | All lessons with approved/pending word counts *(added)* |
| GET | `/api/words?status=pending` | Words waiting for review *(added)* |
| POST | `/api/words/approve-all` | Approve all pending words in a category, body `{"category": "numbers"}` 🔒 *(added)* |
| POST | `/api/words/<id>/audio` | Upload a recording (form field `audio`, max 1 MB, audio only) 🔒 *(added)* |
| POST | `/api/reviewer/check` | Check a reviewer PIN 🔒 *(added)* |
| GET | `/api/progress/<user_id>` | Words known and lessons done *(added)* |

🔒 = needs the header `X-Reviewer-PIN: <PIN>`. Missing → 401, wrong → 403, 5 wrong in 10 minutes → 429.

Word results include `audio_url`: the address of the recording, or `null` if none exists yet.

```
GET /api/translate?q=Thank you
{"audio": "audio/thagatchari.mp3", "audio_url": null, "input": "Thank you",
 "mayek": "ꯊꯒꯠꯆꯔꯤ", "roman": "thagatchari", "source": "dictionary"}
```

## Testing

```bash
python -m pytest -v
```

| # | Test | # | Test |
|---|---|---|---|
| 1 | Transliterate *khurumjari* | 7 | Adding a word without `roman` → 400 |
| 2 | *ising* ends with NGOU LONSUM | 8 | Empty query → 400 |
| 3 | Round trip Roman → Mayek → Roman | 9 | `words.csv` loads; original 7 words unchanged; new words pending |
| 4 | "Thank you!" from the dictionary | 10 | Lesson list (Greetings = lesson 1) |
| 5 | "computer" → not found | 11 | Audio upload saves the file and its path |
| 6 | "mother" hidden until approved | 12 | Approve all in a category |
| 13 | Reviewer PIN: 401 / 403 / 200, lock after 5 wrong | 14 | Uploads: PIN, real audio only, max 1 MB |
| 15 | Paths absolute, debug mode off by default | | |

Tests 1–8 are Table 6.1 of the report. Tests use a temporary database and audio folder, so your
real data is never changed.

## Limitations (honest list)

- **Sample data:** about 50 basic words, not yet verified by native speakers.
- **No machine translation yet:** `mt_model()` is an empty hook, so sentences with unknown
  words are reported as "not found" instead of being translated.
- **Few recordings:** the recording feature works, but no real native speakers have recorded
  words yet. Without a recording, the browser's TTS reads the Roman spelling (labelled "TTS fallback").
- **Transliteration is rule-based:** common spellings work; irregular words and long vowels
  (e.g. ꯑꯃꯥ) may need manual entry.
- **One shared PIN, no accounts:** all reviewers share one PIN, and all visitors share the same
  "Demo Learner" progress. Real use needs personal accounts and roles.
- **Weekly chart** is stored in the browser (the database has no dates yet).

## Future scope

| Phase | Work |
|---|---|
| Phase 1 | Meitei phrasebook, more lessons, recordings by native speakers and elders |
| Phase 2 | AI translation with a fine-tuned **IndicTrans2** model plugged into `mt_model()`; speech-to-text and text-to-speech |
| Phase 3 | **Thadou** and **Tangkhul**, built together with their communities |
| Phase 4 | Cross-platform **Flutter** mobile app with offline word packs; school partnerships and an open API |

## References

See Chapter 2 and the References section of the project report (UNESCO, Census of India,
Unicode Meetei Mayek chart U+ABC0–U+ABFF, IndicTrans2 by Gala et al. 2023, Haddow et al. 2022).
