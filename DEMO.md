# LonBridge: 3-Minute Demo Script

**Before you start (1 minute before the demo):**

1. Delete `lonbridge.db` so the demo starts with fresh sample data.
2. Double-click **`run.bat`** (Windows) or run `./run.sh` (Mac). The browser opens
   <http://127.0.0.1:5000>.
3. Keep a second window ready with a terminal in the project folder, for the tests at the end.

---

## The demo (about 3 minutes)

| # | Time | What to click / type | What to say (one line) |
|---|---|---|---|
| 1 | 0:00 | Show the **Home** screen. | "This is LonBridge, a translator and learning app for tribal languages, starting with Meiteilon. *Khurumjari* means hello, shown in Meetei Mayek and Roman." |
| 2 | 0:15 | Point to **Word of the day** and the **lesson progress bar**. | "Every day the learner sees a new word, and the bar shows how much of the lesson they know." |
| 3 | 0:25 | Tap **Translate**. Type `Thank you!` and press **Translate**. | "The engine checks the curated dictionary first. *Thank you* becomes *thagatchari*. The green badge shows it came from the dictionary." |
| 4 | 0:45 | Press the **🔊** speaker. | "Real native recordings come later. For now this is the browser's voice, clearly labelled as a TTS fallback." |
| 5 | 0:55 | Type `water computer` and press **Translate**. | "*Computer* is not in the word bank, so the app says so. It never guesses, because a wrong translation is worse than none for a learner." |
| 6 | 1:10 | Press the **⇄** swap button. Type `khurumjari`, then try `ꯏꯁꯤꯡ` (or any Mayek word). | "This is the transliterator. It converts Roman spelling to Meetei Mayek and back using the rules of the script: vowel signs, lonsum and apun." |
| 7 | 1:30 | Tap **Learn**. Click the card to flip it. Press **Got it** on both cards. | "Flashcards: Meetei Mayek on the front, meaning on the back. Every answer is saved to the database." |
| 8 | 1:55 | Tap **Contribute**. Type English `rice`, Roman `chak`. Show the live Mayek preview. Press **Submit for review**. | "Native speakers can add words. A new word is saved as *pending*, so learners can't see it yet." |
| 9 | 2:15 | In **Elder Reviewer**, press **Approve** next to *chak*, then **Try it ›**. | "An elder approves it, and now it translates. This is how we keep the data accurate." |
| 10 | 2:35 | Tap **Progress**. | "The learner sees words known, lessons done and this week's activity." |
| 11 | 2:45 | In the terminal run `python -m pytest -v`. | "All 8 test cases from Table 6.1 of my report pass." |
| 12 | 2:55 | — | "Next phases: IndicTrans2 machine translation, native audio, then Thadou and Tangkhul with their communities." |

**If something goes wrong:** refresh the browser. If the data looks strange, stop the app
(close the window or press `Ctrl+C`), delete `lonbridge.db`, and start again.

---

## Likely viva questions

**1. Why dictionary-first instead of only machine translation?**
For common words a curated dictionary checked by native speakers is always correct, while
machine translation for a low-resource language like Meiteilon can make mistakes. So we use
the dictionary first and only use the MT model for what the dictionary doesn't have. If
nothing is found, we say "not found" instead of guessing.

**2. What is lonsum?**
Meetei Mayek is an abugida: every consonant letter already has an "a" sound. When a consonant
*closes* a syllable (no vowel after it), it is written in a special final form called
*lonsum*. Only seven consonants have one: k, l, m, p, n, t and ng. Example: in *ising*, the
final *ng* is written as NGOU LONSUM (ꯡ).

**3. What is apun?**
Apun (*apun iyek*, ꯭) is a sign that joins a consonant to the next consonant and removes its
built-in "a" sound. My transliterator uses it for a closing consonant that has **no** lonsum
form, such as *s* or *ch*.

**4. Why elder review?**
Tribal languages have many dialects and little written data, so a wrong word could spread
quickly. Every contributed word is saved as *pending* and stays hidden from learners until an
elder reviewer approves it. This is the `status` column in the `words` table.

**5. Why Flask and SQLite?**
Both are free, open source and light. Flask makes a REST API in a few lines of Python, and
Python is also where models like IndicTrans2 run. SQLite needs no server: the whole database
is one file, which is ideal for a prototype and also for offline word packs on a phone.

**6. How would IndicTrans2 plug in?**
`translator.py` already has an empty hook: `mt_model(text)`. In Phase 2 this function would
call a fine-tuned IndicTrans2 model (English → Meitei in Meetei Mayek script) and return its
result marked as `source: "machine translation"`. Nothing else changes: the dictionary is
still checked first, and MT results can be sent to elders for review.

**7. How would offline mode work?**
The app would download "word packs": a small SQLite file with the approved words, lessons
and audio for a topic. Because the engine is dictionary-first, translation and lessons work
from that local file without internet. Only the MT model and new contributions need a
connection, and contributions can be saved and sent later.

**8. How would you add Thadou and Tangkhul?**
The same pipeline is reused: add a `language` column to the tables, collect and review words
with each community, and add lessons. Both languages use the Roman script, so no
transliterator is needed. For Tangkhul, which is a dialect continuum, the `dialect` tag on
every word records the village, with the Ukhrul dialect as the written standard.

---

## Be honest about these limitations if asked

- Only 7 **sample** words, not yet verified by native speakers.
- The **MT model is not connected**; `mt_model()` is a placeholder.
- **No native recordings yet**; the speaker uses browser TTS and is labelled as a fallback.
- Transliteration is **rule-based**; irregular spellings may need manual entry.
- **No login** yet; anyone can open the reviewer list in this prototype.
