# LonBridge: Demo Script

**Before you start (2 minutes before the demo):**

1. Delete `lonbridge.db` so the demo starts with fresh sample data.
2. Open the **`lonbridge`** folder in VS Code (*File → Open Folder…*).
3. Press **F5** (or *Run and Debug* → green ▶ **"▶ Start LonBridge"**). The browser opens
   <http://127.0.0.1:5000> by itself.
   *No VS Code?* Double-click **`run.bat`** instead.
4. Check the laptop's **microphone** works and the **volume** is up (for steps 9–11).
5. Keep the VS Code terminal visible for the tests at the end.
6. Remember the reviewer PIN: on your laptop it is **`1234`**. (Online it is the PIN you wrote
   in PythonAnywhere's WSGI file.)

*Demo from the online link instead?* Open `https://YOURNAME.pythonanywhere.com`. Everything works
the same, and the audience can scan the QR code on the **ⓘ About** screen to follow on their phones.

---

## The demo (about 4 minutes)

| # | Time | What to click / type | What to say (one line) |
|---|---|---|---|
| 1 | 0:00 | Show VS Code, then the **Home** screen in the browser. | "I start LonBridge with one click in VS Code. *Khurumjari* means hello, shown in Meetei Mayek and Roman." |
| 2 | 0:15 | Tap **Translate**. Type `Thank you!` and press **Translate**. | "The engine checks the curated dictionary first. *Thank you* becomes *thagatchari*, from the dictionary." |
| 3 | 0:30 | Press **🔊**. Point to the orange badge. | "This word has no native recording yet, so the browser voice reads it, clearly labelled **TTS fallback**." |
| 4 | 0:45 | Type `water computer` and press **Translate**. | "*Computer* is not in the word bank, so the app says so. It never guesses." |
| 5 | 1:00 | Press **⇄**, type `khurumjari`, press **Transliterate**. Press **⇄** again. | "This is the rule-based transliterator: vowel signs, lonsum and apun, Roman to Meetei Mayek and back." |
| 6 | 1:15 | Tap **Learn**. Click the card to flip it, then **Got it** twice (listen for the ding). | "Flashcards for the Greetings lesson. Every answer is saved to the database." |
| 7 | 1:35 | In the **Lesson** dropdown choose **Numbers**. | "The word list has about 50 words in 8 lessons, loaded from a CSV file. Numbers has 10 words, but they're still *pending*, so learners can't see them yet." |
| 8 | 1:50 | Tap **Go to Elder Review**. Next to **numbers**, press **Approve all in this category**. Type the PIN `1234`, press **OK**. | "Only an elder reviewer with the PIN can approve. Here I approve the whole numbers category." |
| 9 | 2:05 | Scroll up to **Add a word**. Type English `cat`, Roman `houdong`, category `nature`. Show the live Mayek preview. | "Native speakers can add new words; the Meetei Mayek spelling appears as they type." |
| 10 | 2:20 | Press **🎤 Record pronunciation**, say "houdong", let it stop. Play it back. Press **Submit for review**. | "They can record the real pronunciation. It's uploaded with the word and stays pending." |
| 11 | 2:45 | In the review list, press **▶** next to *houdong*, then **Approve**, then **Try it ›**. Press **🔊**. | "The elder listens, approves, and now the word translates with a green **Native recording** badge: a real voice." |
| 12 | 3:10 | Tap **Learn**, choose **Numbers** (show *ama, ani…*), then **Nature**. Scroll to **🎧 Listen**, press ▶. | "Approved words appear in the lessons at once, and the Listen list collects every native recording." |
| 13 | 3:30 | Tap **Progress**. | "The learner sees words known, lessons done and this week's activity." |
| 14 | 3:40 | Tap **ⓘ** (top right). Scroll to the QR code. | "The About page has the project details and a QR code of the site's own link. On the online version you can scan it now." |
| 15 | 3:50 | In VS Code: *Terminal → Run Task… → Run Tests (pytest)*. | "All 15 tests pass: the 8 from Table 6.1 of my report plus 7 for the new features and the online safety checks." |
| 16 | 4:05 | — | "Next: real recordings from elders, IndicTrans2 machine translation, then Thadou and Tangkhul." |

**If something goes wrong:**
- **Page looks stuck:** refresh the browser.
- **Microphone blocked:** click the 🔒 or 🎤 icon in the address bar → *Allow*, then try again. If
  there is no microphone, skip steps 10–11 and say that recording needs a microphone.
- **Data looks strange:** stop the app (red ■ in VS Code), delete `lonbridge.db`, press F5 again.
- **"too many wrong PINs":** wait 10 minutes, or restart the app (the counter is reset).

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
quickly. Every contributed word, and every word in the CSV list, is saved as *pending* and
stays hidden from learners until an elder approves it. This is the `status` column in the
`words` table. "Approve all in this category" is a shortcut for an elder who has checked a
whole list.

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
and audio recordings for a topic. Because the engine is dictionary-first, translation,
lessons and listening work from that local file without internet. Only the MT model and new
contributions need a connection, and contributions can be saved and sent later.

**8. How would you add Thadou and Tangkhul?**
The same pipeline is reused: add a `language` column to the tables, collect words in a CSV
with each community, record elders' voices, and add lessons. Both languages use the Roman
script, so no transliterator is needed. For Tangkhul, which is a dialect continuum, the
`dialect` tag on every word records the village, with the Ukhrul dialect as the standard.

**9. How does the recording work?**
The browser's **MediaRecorder** API records the microphone for up to 5 seconds as a WebM
audio file. JavaScript uploads it to `POST /api/words/<id>/audio`, Flask saves it as
`static/audio/<roman>.webm` and stores the path in `words.audio_file`. When a word has a
recording, the speaker plays it; otherwise it falls back to text-to-speech.

**10. How do you add more words?**
Edit `data/words.csv` (one row per word, status `pending`) and restart the app: new rows are
added to the database and the Meetei Mayek column is generated by `translit.py`. Words can
also be added in the app on the Contribute screen.

**11. How is it safe to put online?**
Everyone can translate, learn and add words, but approving and uploading recordings need the
**reviewer PIN**. The PIN is set as an environment variable on the server, so it is never in the
code on GitHub. After 5 wrong PINs, that address must wait 10 minutes. Uploads are limited to
1 MB and the server checks the first bytes of the file, so only real audio is accepted. Debug
mode is off online, and contributed text is shown with `textContent`, so it can never run as code.

**12. How does the QR code work without an outside service?**
`static/qr.js` follows the QR standard: it turns the link into bytes, adds Reed–Solomon error
correction (level M, about 15% of the code can be damaged), places the bits in the grid and
picks the best of the 8 mask patterns. The browser draws it as an SVG image of the page's own
address (`location.origin`), so the same code works on the laptop and online.

---

## Be honest about these limitations if asked

- About 50 **sample** words, not yet verified by native speakers.
- The **MT model is not connected**; `mt_model()` is a placeholder.
- **No native speakers have recorded yet**; the feature works, but most words use the TTS fallback.
- Transliteration is **rule-based**; irregular spellings and long vowels may need manual entry.
- **No personal accounts** yet: reviewers share one PIN, and all visitors share the same "Demo Learner" progress.
