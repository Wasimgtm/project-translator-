// LonBridge web UI - plain JavaScript, no frameworks.
// Every screen talks to the Flask REST API in app.py.

const USER_ID = 1;            // "Demo Learner" from the seed data
const LESSON_ID = 1;          // "Greetings"
const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------------------
// API helpers: send a request and return the JSON reply (or throw an error).
// ---------------------------------------------------------------------------
async function getJSON(url) {
  const res = await fetch(url);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

async function postJSON(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

// Message under a form (green = ok, red = error).
function showMsg(el, text, isError = false) {
  el.textContent = text;
  el.classList.toggle("error", isError);
}

// Small pop-up message at the bottom of the phone.
let toastTimer;
function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 2500);
}

// ---------------------------------------------------------------------------
// Text-to-speech FALLBACK. Browsers have no Meiteilon voice, so this reads
// the Roman spelling aloud. It is NOT a native-speaker recording.
// ---------------------------------------------------------------------------
function speak(text) {
  if (!text) return;
  if (!("speechSynthesis" in window)) return toast("This browser has no speech support.");
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "hi-IN";      // an Indian voice is closer than an English one
  u.rate = 0.8;
  speechSynthesis.speak(u);
}

// ---------------------------------------------------------------------------
// Navigation: show one screen, highlight its nav button, load fresh data.
// ---------------------------------------------------------------------------
const loaders = {
  home: loadHome,
  learn: loadLesson,
  contribute: loadPending,
  progress: loadProgress,
};

function show(name) {
  document.querySelectorAll(".screen").forEach((s) =>
    s.classList.toggle("active", s.id === name));
  document.querySelectorAll(".bottom-nav button").forEach((b) =>
    b.classList.toggle("active", b.dataset.go === name));
  $("content").scrollTop = 0;
  if (loaders[name]) loaders[name]();
}

// Any element with data-go="screen" switches screens (nav bar and home tiles).
document.querySelectorAll("[data-go]").forEach((b) =>
  b.addEventListener("click", () => show(b.dataset.go)));

// ---------------------------------------------------------------------------
// 1. HOME: word of the day + lesson progress bar
// ---------------------------------------------------------------------------
let wordOfDay = null;

async function loadHome() {
  try {
    wordOfDay = await getJSON("/api/word-of-the-day");
    $("wotdMayek").textContent = wordOfDay.mayek;
    $("wotdRoman").textContent = wordOfDay.roman;
    $("wotdEnglish").textContent = wordOfDay.english;
  } catch (e) {
    $("wotdMayek").textContent = "–";
    $("wotdEnglish").textContent = e.message;
  }

  // Lesson progress = words known in the lesson / words in the lesson.
  try {
    const [words, prog] = await Promise.all([
      getJSON(`/api/lessons/${LESSON_ID}`),
      getJSON(`/api/progress/${USER_ID}`),
    ]);
    const known = words.filter((w) => prog.known_word_ids.includes(w.id)).length;
    const pct = words.length ? Math.round((known / words.length) * 100) : 0;
    $("lessonBar").style.width = pct + "%";
    $("lessonText").textContent = `${known} / ${words.length} words`;
  } catch (e) {
    $("lessonText").textContent = e.message;
  }
}

$("wotdSpeak").addEventListener("click", () => wordOfDay && speak(wordOfDay.roman));

// ---------------------------------------------------------------------------
// 2. TRANSLATE  (two modes, switched with the swap button)
//    "translate":     English -> Meiteilon   (GET /api/translate)
//    "transliterate": Roman <-> Meetei Mayek (GET /api/transliterate)
// ---------------------------------------------------------------------------
let mode = "translate";
let missingWord = "";                     // first unknown word, for "Add it"
const MAYEK_LETTER = /[ꯀ-꯿]/;   // any Meetei Mayek character

function setMode(newMode) {
  mode = newMode;
  const tr = mode === "translate";
  $("modeFrom").textContent = tr ? "English" : "Roman";
  $("modeTo").textContent = tr ? "Meiteilon" : "Meetei Mayek";
  $("modeHint").textContent = tr
    ? "Translate English into Meiteilon"
    : "Type Roman (e.g. ising) or Meetei Mayek; the direction is detected for you";
  $("q").placeholder = tr ? "Type a word, e.g. thank you" : "e.g. khurumjari or ꯏꯁꯤꯡ";
  $("goBtn").textContent = tr ? "Translate" : "Transliterate";
  $("swapBtn").classList.toggle("turned", !tr);
  $("result").hidden = $("notFound").hidden = true;
  showMsg($("translateMsg"), "");
}

$("swapBtn").addEventListener("click", () =>
  setMode(mode === "translate" ? "transliterate" : "translate"));

// Fill in the result card.
function showResult({ mayek, roman, badge, badgeAlt, note }) {
  $("resMayek").textContent = mayek;
  $("resRoman").textContent = roman;
  $("resBadge").textContent = badge;
  $("resBadge").classList.toggle("alt", !!badgeAlt);
  $("resInput").textContent = note;
  $("result").hidden = false;
}

$("translateForm").addEventListener("submit", async (e) => {
  e.preventDefault();                       // stop the page reloading
  const q = $("q").value.trim();
  const msg = $("translateMsg");
  $("result").hidden = $("notFound").hidden = true;
  showMsg(msg, "");
  if (!q) return showMsg(msg, "Please type something first.", true);

  try {
    if (mode === "translate") {
      const r = await getJSON("/api/translate?q=" + encodeURIComponent(q));
      if (r.mayek) {
        showResult({ mayek: r.mayek, roman: r.roman, badge: "source: " + r.source,
                     note: `“${r.input}”` });
      } else {
        // Never guess: say clearly which words are missing.
        missingWord = (r.missing || [])[0] || q;
        $("notFoundText").textContent =
          `We don't have “${(r.missing || []).join(", ")}” yet. ` +
          "Native speakers can add it, and an elder will review it.";
        $("notFound").hidden = false;
      }
    } else {
      // Transliterate: detect the script of the input.
      const to = MAYEK_LETTER.test(q) ? "roman" : "mayek";
      const r = await getJSON(`/api/transliterate?to=${to}&q=` + encodeURIComponent(q));
      showResult({
        mayek: to === "mayek" ? r.output : r.input,
        roman: to === "mayek" ? r.input : r.output,
        badge: to === "mayek" ? "Roman → Mayek" : "Mayek → Roman",
        badgeAlt: true,
        note: "Rule-based transliteration (spelling only, not meaning)",
      });
    }
  } catch (err) {
    showMsg(msg, err.message, true);
  }
});

$("resSpeak").addEventListener("click", () => speak($("resRoman").textContent));

// "Add it to the word bank" -> open Contribute with the word filled in.
$("addMissingBtn").addEventListener("click", () => {
  show("contribute");
  $("fEnglish").value = missingWord;
  $("fRoman").focus();
});

// Open Translate and translate `text` straight away (used by "Try it").
function translateNow(text) {
  setMode("translate");
  show("translate");
  $("q").value = text;
  $("translateForm").requestSubmit();
}

// ---------------------------------------------------------------------------
// 3. LEARN: flashcards from /api/lessons/1. Click a card to flip it.
// ---------------------------------------------------------------------------
let cards = [];
let cardIndex = 0;

async function loadLesson() {
  try {
    cards = await getJSON(`/api/lessons/${LESSON_ID}`);
    cardIndex = 0;
    showCard();
  } catch (e) {
    showMsg($("learnMsg"), e.message, true);
  }
}

function showCard() {
  $("flashcard").classList.remove("flipped");     // always start on the front
  const done = cardIndex >= cards.length;

  // Progress dots
  $("dots").textContent = "";
  cards.forEach((_, i) => {
    const d = document.createElement("span");
    if (i < cardIndex) d.className = "done";
    if (i === cardIndex) d.className = "now";
    $("dots").append(d);
  });

  $("gotBtn").disabled = done;
  $("againBtn").textContent = done ? "Start again" : "Again";

  if (done) {
    $("cardCount").textContent = cards.length ? "Complete!" : "";
    $("fcMayek").textContent = cards.length ? "🎉" : "–";
    showMsg($("learnMsg"), cards.length ? "Lesson complete. Well done!" : "No words in this lesson yet.");
    return;
  }
  const c = cards[cardIndex];
  $("cardCount").textContent = `Card ${cardIndex + 1} of ${cards.length}`;
  $("fcMayek").textContent = c.mayek;
  $("fcRoman").textContent = c.roman;
  $("fcEnglish").textContent = c.english;
}

// Flip the card on click, Enter or Space.
function flipCard() {
  if (cardIndex < cards.length) $("flashcard").classList.toggle("flipped");
}
$("flashcard").addEventListener("click", flipCard);
$("flashcard").addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flipCard(); }
});

// The speaker on the back of the card should not flip the card.
$("fcSpeak").addEventListener("click", (e) => {
  e.stopPropagation();
  speak($("fcRoman").textContent);
});

// Save the answer with POST /api/progress, then show the next card.
async function answer(known) {
  if (cardIndex >= cards.length) return loadLesson();   // "Start again"
  const c = cards[cardIndex];
  try {
    const r = await postJSON("/api/progress", { user_id: USER_ID, word_id: c.id, known });
    showMsg($("learnMsg"), `Saved · words known: ${r.words_known}`);
    if (known) countToday();
    else cards.push(c);          // "Again": see this card once more at the end
    cardIndex++;
    showCard();
  } catch (e) {
    showMsg($("learnMsg"), e.message, true);
  }
}

$("againBtn").addEventListener("click", () => answer(0));
$("gotBtn").addEventListener("click", () => answer(1));

// ---------------------------------------------------------------------------
// 4. CONTRIBUTE & REVIEW
// ---------------------------------------------------------------------------

// Live preview of the Meetei Mayek spelling while typing.
let previewTimer;
$("fRoman").addEventListener("input", () => {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(async () => {
    const q = $("fRoman").value.trim();
    if (!q) return ($("fPreview").textContent = "");
    try {
      const r = await getJSON("/api/transliterate?to=mayek&q=" + encodeURIComponent(q));
      $("fPreview").textContent = r.output;
    } catch { /* ignore preview errors */ }
  }, 250);
});

// Submit a new word -> saved as "pending".
$("wordForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const r = await postJSON("/api/words", {
      english: $("fEnglish").value,
      roman: $("fRoman").value,
      category: $("fCategory").value,
      dialect: $("fDialect").value,
    });
    showMsg($("wordMsg"), `Saved as word #${r.id}. Status: pending review.`);
    toast("Thank you! Sent for elder review.");
    $("wordForm").reset();
    $("fPreview").textContent = "";
    loadPending();
  } catch (err) {
    showMsg($("wordMsg"), err.message, true);
  }
});

// Elder Reviewer list: every pending word with an Approve button.
async function loadPending() {
  const list = $("pendingList");
  try {
    const words = await getJSON("/api/words?status=pending");
    $("pendingCount").textContent = `${words.length} pending`;
    list.textContent = "";
    if (!words.length) {
      const li = document.createElement("li");
      li.className = "empty";
      li.textContent = "Nothing waiting for review 🎉";
      list.append(li);
      return;
    }
    for (const w of words) list.append(pendingRow(w));
  } catch (e) {
    list.textContent = e.message;
  }
}

// One row of the review list. Built with textContent, so text typed by
// contributors is shown as plain text and can never run as HTML/JavaScript.
function pendingRow(w) {
  const li = document.createElement("li");

  const mayek = document.createElement("span");
  mayek.className = "mayek";
  mayek.lang = "mni";
  mayek.textContent = w.mayek;

  const info = document.createElement("span");
  info.className = "info";
  const roman = document.createElement("b");
  roman.textContent = w.roman;
  const meta = document.createElement("div");
  meta.className = "muted small";
  meta.textContent = `${w.english} · ${w.category} · ${w.dialect}`;
  info.append(roman, meta);

  const btn = document.createElement("button");
  btn.className = "btn green";
  btn.textContent = "Approve";
  let approved = false;
  btn.addEventListener("click", async () => {
    // Second click: the word is approved, so "Try it" opens Translate.
    if (approved) return translateNow(w.english);

    btn.disabled = true;
    try {
      await postJSON(`/api/words/${w.id}/approve`);
      approved = true;
      toast(`“${w.english}” approved. Learners can see it now.`);
      btn.textContent = "Try it ›";
      btn.className = "btn coral-bg";
      const n = parseInt($("pendingCount").textContent, 10) - 1;
      $("pendingCount").textContent = `${Math.max(n, 0)} pending`;
    } catch (e) {
      toast(e.message);
    }
    btn.disabled = false;
  });

  li.append(mayek, info, btn);
  return li;
}

// ---------------------------------------------------------------------------
// 5. PROGRESS: words known (from the API) + weekly chart (this browser)
// ---------------------------------------------------------------------------

// The database has no dates yet, so daily "Got it" counts are kept in the
// browser's localStorage. Key: "YYYY-MM-DD", value: count.
const WEEK_KEY = "lonbridge-week";
const dateKey = (d) => d.toLocaleDateString("en-CA");   // gives YYYY-MM-DD

function countToday() {
  const week = JSON.parse(localStorage.getItem(WEEK_KEY) || "{}");
  const today = dateKey(new Date());
  week[today] = (week[today] || 0) + 1;
  localStorage.setItem(WEEK_KEY, JSON.stringify(week));
}

async function loadProgress() {
  // Words known and lessons done.
  try {
    const [prog, words] = await Promise.all([
      getJSON(`/api/progress/${USER_ID}`),
      getJSON(`/api/lessons/${LESSON_ID}`),
    ]);
    $("statWords").textContent = prog.words_known;
    const lessonDone = words.length > 0 && words.every((w) => prog.known_word_ids.includes(w.id));
    $("statLessons").textContent = lessonDone ? 1 : 0;
  } catch (e) {
    $("statWords").textContent = "?";
  }

  // Weekly chart: Monday to Sunday of the current week.
  const week = JSON.parse(localStorage.getItem(WEEK_KEY) || "{}");
  const now = new Date();
  const monday = new Date(now);
  monday.setDate(now.getDate() - ((now.getDay() + 6) % 7));
  const days = [...Array(7)].map((_, i) => {
    const d = new Date(monday);
    d.setDate(monday.getDate() + i);
    return { label: "MTWTFSS"[i], count: week[dateKey(d)] || 0, today: dateKey(d) === dateKey(now) };
  });
  const max = Math.max(1, ...days.map((d) => d.count));

  const chart = $("weekChart");
  chart.textContent = "";
  for (const d of days) {
    const day = document.createElement("div");
    day.className = "day" + (d.today ? " today" : "");
    const count = document.createElement("span");
    count.className = "count";
    count.textContent = d.count || "";
    const col = document.createElement("div");
    col.className = "col";
    col.style.height = (d.count / max) * 80 + "%";   // 80%: leave room for labels
    const label = document.createElement("span");
    label.textContent = d.label;
    day.append(count, col, label);
    chart.append(day);
  }
}

// ---------------------------------------------------------------------------
// Start-up
// ---------------------------------------------------------------------------
// Open the screen named in the link, e.g. http://127.0.0.1:5000/#learn
const startScreen = location.hash.slice(1);
const isScreen = document.getElementById(startScreen)?.classList.contains("screen");
show(isScreen ? startScreen : "home");

// A link like http://127.0.0.1:5000/?q=thank%20you opens Translate and runs it.
const startQuery = new URLSearchParams(location.search).get("q");
if (startQuery) translateNow(startQuery);
