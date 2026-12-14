// LonBridge web UI - plain JavaScript, no frameworks.
// Every screen talks to the Flask REST API in app.py.

const USER_ID = 1;            // "Demo Learner" from the seed data
const LESSON_ID = 1;          // "Greetings"
const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------------------
// API helpers: send a request and return the JSON reply.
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

// Show a message under a form (green = ok, red = error).
function showMsg(el, text, isError = false) {
  el.textContent = text;
  el.classList.toggle("error", isError);
}

// ---------------------------------------------------------------------------
// Text-to-speech FALLBACK. There is no Meiteilon voice in browsers, so this
// reads the Roman spelling aloud. It is NOT a native-speaker recording.
// ---------------------------------------------------------------------------
function speak(text) {
  if (!text || !("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "hi-IN";      // an Indian voice is closer than an English one
  u.rate = 0.8;
  speechSynthesis.speak(u);
}

// ---------------------------------------------------------------------------
// Navigation: show one screen, highlight its bottom-nav button,
// and load fresh data for that screen.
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
  if (loaders[name]) loaders[name]();
}

// Any button with data-go="screen" switches screens (nav bar and home tiles).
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
    $("lessonText").textContent = `${known} of ${words.length} words learned`;
  } catch (e) {
    $("lessonText").textContent = e.message;
  }
}

// "Listen" tile: hear the word of the day.
$("listenTile").addEventListener("click", () => wordOfDay && speak(wordOfDay.roman));

// ---------------------------------------------------------------------------
// 2. TRANSLATE
// ---------------------------------------------------------------------------
$("translateForm").addEventListener("submit", async (e) => {
  e.preventDefault();                       // stop the page reloading
  const q = $("q").value.trim();
  const msg = $("translateMsg");
  $("result").hidden = true;
  if (!q) return showMsg(msg, "Please type a word.", true);

  try {
    const r = await getJSON("/api/translate?q=" + encodeURIComponent(q));
    if (r.mayek) {
      $("resMayek").textContent = r.mayek;
      $("resRoman").textContent = r.roman;
      $("resSource").textContent = r.source;
      $("result").hidden = false;
      showMsg(msg, "");
    } else {
      // Never guess: say clearly which words are missing.
      showMsg(msg, "Not in the word bank yet: " + (r.missing || []).join(", ") +
                   ". You can add it on the Contribute screen.", true);
    }
  } catch (err) {
    showMsg(msg, err.message, true);
  }
});

$("resSpeak").addEventListener("click", () => speak($("resRoman").textContent));

// ---------------------------------------------------------------------------
// 3. VOCABULARY: flashcards from /api/lessons/1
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
  const done = cardIndex >= cards.length;
  $("againBtn").disabled = $("gotBtn").disabled = done;
  if (done) {
    $("cardCount").textContent = cards.length ? "Lesson complete!" : "No words yet";
    $("fcMayek").textContent = "✓";
    $("fcRoman").textContent = cards.length ? "Well done" : "";
    $("fcEnglish").textContent = cards.length ? "Open Learn again to repeat." : "";
    return;
  }
  const c = cards[cardIndex];
  $("cardCount").textContent = `Card ${cardIndex + 1} of ${cards.length}`;
  $("fcMayek").textContent = c.mayek;
  $("fcRoman").textContent = c.roman;
  $("fcEnglish").textContent = c.english;
  showMsg($("learnMsg"), "");
}

// Save the answer with POST /api/progress, then show the next card.
async function answer(known) {
  const c = cards[cardIndex];
  try {
    const r = await postJSON("/api/progress", { user_id: USER_ID, word_id: c.id, known });
    showMsg($("learnMsg"), `Saved. Words known: ${r.words_known}`);
    if (known) countToday();
    if (!known) cards.push(c);   // "Again": see this card once more at the end
    cardIndex++;
    showCard();
  } catch (e) {
    showMsg($("learnMsg"), e.message, true);
  }
}

$("againBtn").addEventListener("click", () => answer(0));
$("gotBtn").addEventListener("click", () => answer(1));
$("fcSpeak").addEventListener("click", () => speak($("fcRoman").textContent));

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
    const r = await getJSON("/api/transliterate?to=mayek&q=" + encodeURIComponent(q));
    $("fPreview").textContent = r.output;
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
    showMsg($("wordMsg"), `Thank you! Word #${r.id} is waiting for elder review.`);
    $("wordForm").reset();
    $("fPreview").textContent = "";
    loadPending();
  } catch (err) {
    showMsg($("wordMsg"), err.message, true);
  }
});

// Reviewer list: every pending word with an Approve button.
async function loadPending() {
  const list = $("pendingList");
  list.textContent = "";
  try {
    const words = await getJSON("/api/words?status=pending");
    if (!words.length) {
      const li = document.createElement("li");
      li.textContent = "Nothing waiting for review.";
      list.append(li);
      return;
    }
    for (const w of words) {
      // Build each row with textContent (safe: no HTML from users is run).
      const li = document.createElement("li");
      const mayek = document.createElement("span");
      mayek.className = "mayek";
      mayek.textContent = w.mayek;
      const info = document.createElement("span");
      info.className = "info";
      info.innerHTML = "<b></b><br><small class='muted'></small>";
      info.querySelector("b").textContent = w.roman;
      info.querySelector("small").textContent = `${w.english} · ${w.category} · ${w.dialect}`;
      const btn = document.createElement("button");
      btn.className = "btn green";
      btn.textContent = "Approve";
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        await postJSON(`/api/words/${w.id}/approve`);
        loadPending();
      });
      li.append(mayek, info, btn);
      list.append(li);
    }
  } catch (e) {
    list.textContent = e.message;
  }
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
    const lessonDone = words.length && words.every((w) => prog.known_word_ids.includes(w.id));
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

// Start on the Home screen, or on the screen named in the link,
// e.g. http://127.0.0.1:5000/#translate (handy for screenshots).
const startScreen = location.hash.slice(1);
const isScreen = document.getElementById(startScreen)?.classList.contains("screen");
show(isScreen ? startScreen : "home");

// A link like http://127.0.0.1:5000/?q=thank%20you opens Translate and runs it.
const startQuery = new URLSearchParams(location.search).get("q");
if (startQuery) {
  show("translate");
  $("q").value = startQuery;
  $("translateForm").requestSubmit();
}
