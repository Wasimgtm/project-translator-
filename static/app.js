// LonBridge web UI - plain JavaScript, no frameworks.
// Every screen talks to the Flask REST API in app.py.

const USER_ID = 1;            // "Demo Learner" from the seed data
const $ = (id) => document.getElementById(id);

// The lesson the learner chose (remembered in this browser). Lesson 1 = Greetings.
let currentLessonId = Number(localStorage.getItem("lonbridge-lesson")) || 1;

// ---------------------------------------------------------------------------
// API helpers: send a request and return the JSON reply (or throw an error).
// ---------------------------------------------------------------------------
async function getJSON(url) {
  const res = await fetch(url);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

async function postJSON(url, body = {}, headers = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

// ---------------------------------------------------------------------------
// Reviewer PIN. Approving words and uploading recordings need the PIN.
// It is asked once, checked by the server, and kept only until this tab
// is closed (sessionStorage). Everybody else can still translate, learn
// and add words.
// ---------------------------------------------------------------------------
const PIN_KEY = "lonbridge-pin";

// Show the PIN box and wait. Returns the typed PIN, or null for "Cancel".
function askPin(message) {
  return new Promise((resolve) => {
    const dlg = $("pinDialog");
    $("pinMsg").textContent = message;
    $("pinInput").value = "";
    dlg.returnValue = "";                    // Esc key or Cancel = no PIN
    dlg.showModal();
    $("pinInput").focus();
    dlg.onclose = () => resolve(dlg.returnValue === "ok" ? $("pinInput").value.trim() : null);
  });
}

$("pinCancel").addEventListener("click", () => $("pinDialog").close("cancel"));
// OK button or Enter key = submit the PIN
$("pinDialog").querySelector("form").addEventListener("submit", (e) => {
  e.preventDefault();
  $("pinDialog").close("ok");
});

// Returns a working PIN (asks for it if needed) or throws an Error.
async function getPin() {
  const saved = sessionStorage.getItem(PIN_KEY);
  if (saved) return saved;
  let message = "Only elder reviewers can do this. Enter the reviewer PIN.";
  for (;;) {
    const pin = await askPin(message);
    if (!pin) throw new Error("Reviewer PIN needed.");
    const res = await fetch("/api/reviewer/check", {
      method: "POST", headers: { "X-Reviewer-PIN": pin } });
    if (res.ok) {
      sessionStorage.setItem(PIN_KEY, pin);
      toast("Reviewer PIN accepted.");
      return pin;
    }
    const data = await res.json();
    if (res.status === 429) throw new Error(data.error);    // too many wrong tries
    message = "Wrong PIN. Please try again.";
  }
}

// Run fn(headers) with the reviewer PIN header. If the server refuses the
// saved PIN (it was changed), forget it so the next try asks again.
async function asReviewer(fn) {
  const pin = await getPin();
  try {
    return await fn({ "X-Reviewer-PIN": pin });
  } catch (e) {
    if (/PIN/i.test(e.message)) sessionStorage.removeItem(PIN_KEY);
    throw e;
  }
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

// Create an element with a class and text (text is always safe plain text).
function el(tag, className = "", text = "") {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (text) e.textContent = text;
  return e;
}

// ---------------------------------------------------------------------------
// SOUND
// 1. A real native-speaker recording, if the word has one (audio_url).
// 2. Otherwise the browser's text-to-speech FALLBACK reading the Roman
//    spelling. Browsers have no Meiteilon voice, so this is only a rough guide.
// ---------------------------------------------------------------------------
let player = null;   // the recording that is playing now

function speak(text) {
  if (!text) return;
  if (!("speechSynthesis" in window)) return toast("This browser has no speech support.");
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "hi-IN";      // an Indian voice is closer than an English one
  u.rate = 0.8;
  speechSynthesis.speak(u);
}

function playWord(word) {
  if (!word) return;
  if (player) player.pause();
  if (word.audio_url) {
    player = new Audio(word.audio_url);
    player.play().catch(() => speak(word.roman));   // if it cannot play, use TTS
  } else {
    speak(word.roman);
  }
}

// Green "Native recording" or orange "TTS fallback" badge next to a speaker.
function setAudioBadge(badge, hasRecording) {
  badge.textContent = hasRecording ? "Native recording" : "TTS fallback";
  badge.className = "badge " + (hasRecording ? "native" : "tts");
}

// Short "ding" for "Got it", generated with the Web Audio API (no file needed).
let audioCtx = null;
function tapSound() {
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const t = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(660, t);                       // start note
    osc.frequency.exponentialRampToValueAtTime(1320, t + 0.08); // slide up
    gain.gain.setValueAtTime(0.0001, t);                        // quick fade in/out
    gain.gain.exponentialRampToValueAtTime(0.25, t + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.15);
    osc.connect(gain).connect(audioCtx.destination);
    osc.start(t);
    osc.stop(t + 0.16);
  } catch { /* no sound support: ignore */ }
}

// ---------------------------------------------------------------------------
// Navigation: show one screen, highlight its nav button, load fresh data.
// ---------------------------------------------------------------------------
const loaders = {
  home: loadHome,
  learn: loadLearn,
  contribute: loadPending,
  progress: loadProgress,
  about: loadAbout,
};

function show(name) {
  document.querySelectorAll(".screen").forEach((s) =>
    s.classList.toggle("active", s.id === name));
  document.querySelectorAll(".bottom-nav button").forEach((b) =>
    b.classList.toggle("active", b.dataset.go === name));
  $("content").scrollTop = 0;
  if (loaders[name]) loaders[name]();
}

// Any element with data-go="screen" switches screens (nav bar, tiles, buttons).
document.querySelectorAll("[data-go]").forEach((b) =>
  b.addEventListener("click", () => show(b.dataset.go)));

// ---------------------------------------------------------------------------
// 1. HOME: word of the day + progress bar of the current lesson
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

  // Lesson progress = words known in the lesson / approved words in the lesson.
  try {
    const [lessons, words, prog] = await Promise.all([
      getJSON("/api/lessons"),
      getJSON(`/api/lessons/${currentLessonId}`),
      getJSON(`/api/progress/${USER_ID}`),
    ]);
    const lesson = lessons.find((l) => l.id === currentLessonId) || lessons[0];
    $("lessonTitle").textContent = lesson ? lesson.title : "";
    const known = words.filter((w) => prog.known_word_ids.includes(w.id)).length;
    const pct = words.length ? Math.round((known / words.length) * 100) : 0;
    $("lessonBar").style.width = pct + "%";
    $("lessonText").textContent = `${known} / ${words.length} words`;
  } catch (e) {
    $("lessonText").textContent = e.message;
  }
}

$("wotdSpeak").addEventListener("click", () => playWord(wordOfDay));

// ---------------------------------------------------------------------------
// 2. TRANSLATE  (two modes, switched with the swap button)
//    "translate":     English -> Meiteilon   (GET /api/translate)
//    "transliterate": Roman <-> Meetei Mayek (GET /api/transliterate)
// ---------------------------------------------------------------------------
let mode = "translate";
let missingWord = "";                     // first unknown word, for "Add it"
let resultWord = null;                    // {roman, audio_url} of the result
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
function showResult({ mayek, roman, badge, badgeAlt, note, audio_url = null }) {
  resultWord = { roman, audio_url };
  $("resMayek").textContent = mayek;
  $("resRoman").textContent = roman;
  $("resBadge").textContent = badge;
  $("resBadge").classList.toggle("alt", !!badgeAlt);
  $("resInput").textContent = note;
  setAudioBadge($("resAudioBadge"), !!audio_url);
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
                     note: `“${r.input}”`, audio_url: r.audio_url });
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

$("resSpeak").addEventListener("click", () => playWord(resultWord));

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
// 3. LEARN: choose a lesson, flip flashcards, and listen to recordings
// ---------------------------------------------------------------------------
let cards = [];
let cardIndex = 0;

async function loadLearn() {
  await loadLessonList();
  await loadLesson();
  loadListen();
}

// Fill the lesson dropdown, e.g. "Numbers · 10 words".
async function loadLessonList() {
  try {
    const lessons = await getJSON("/api/lessons");
    if (!lessons.some((l) => l.id === currentLessonId) && lessons.length) {
      currentLessonId = lessons[0].id;
    }
    const select = $("lessonSelect");
    select.textContent = "";
    for (const l of lessons) {
      let label = `${l.title} · ${l.words} word${l.words === 1 ? "" : "s"}`;
      if (l.pending) label += ` · ${l.pending} pending`;
      const opt = el("option", "", label);
      opt.value = l.id;
      opt.dataset.pending = l.pending;
      opt.selected = l.id === currentLessonId;
      select.append(opt);
    }
  } catch (e) {
    showMsg($("learnMsg"), e.message, true);
  }
}

$("lessonSelect").addEventListener("change", () => {
  currentLessonId = Number($("lessonSelect").value);
  localStorage.setItem("lonbridge-lesson", currentLessonId);
  loadLesson();
});

async function loadLesson() {
  try {
    cards = await getJSON(`/api/lessons/${currentLessonId}`);
    cardIndex = 0;
    // No approved words yet: explain why and point to Elder Review.
    const empty = cards.length === 0;
    $("lessonEmpty").hidden = !empty;
    $("lessonBody").hidden = empty;
    if (empty) {
      const opt = $("lessonSelect").selectedOptions[0];
      const pending = opt ? Number(opt.dataset.pending) : 0;
      $("cardCount").textContent = "";
      $("lessonEmptyText").textContent = pending
        ? `${pending} word${pending === 1 ? " is" : "s are"} waiting for elder review. ` +
          "Approve them on the Contribute screen, then come back."
        : "Add words to this lesson on the Contribute screen.";
      return;
    }
    showMsg($("learnMsg"), "");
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
    $("dots").append(el("span", i < cardIndex ? "done" : i === cardIndex ? "now" : ""));
  });

  $("gotBtn").disabled = done;
  $("againBtn").textContent = done ? "Start again" : "Again";

  if (done) {
    $("cardCount").textContent = "Complete!";
    $("fcMayek").textContent = "🎉";
    showMsg($("learnMsg"), "Lesson complete. Well done!");
    return;
  }
  const c = cards[cardIndex];
  $("cardCount").textContent = `Card ${cardIndex + 1} of ${cards.length}`;
  $("fcMayek").textContent = c.mayek;
  $("fcRoman").textContent = c.roman;
  $("fcEnglish").textContent = c.english;
  setAudioBadge($("fcAudioBadge"), !!c.audio_url);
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
  playWord(cards[cardIndex]);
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
$("gotBtn").addEventListener("click", () => { tapSound(); answer(1); });

// Listen section: approved words that have a native recording.
async function loadListen() {
  const list = $("listenList");
  try {
    const words = (await getJSON("/api/words?status=approved")).filter((w) => w.audio_url);
    list.textContent = "";
    if (!words.length) {
      list.append(el("li", "empty", "No recordings yet. Record one on the Contribute screen."));
      return;
    }
    for (const w of words) {
      const li = el("li");
      const info = el("span", "info");
      info.append(el("b", "", w.roman), el("div", "muted small", w.english));
      const play = el("button", "play", "▶");
      play.type = "button";
      play.setAttribute("aria-label", `Play ${w.roman}`);
      play.addEventListener("click", () => playWord(w));
      const mayek = el("span", "mayek", w.mayek);
      mayek.lang = "mni";
      li.append(mayek, info, play);
      list.append(li);
    }
  } catch (e) {
    list.textContent = e.message;
  }
}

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

// --- Record a pronunciation with the microphone (MediaRecorder) ------------
const MAX_REC_MS = 5000;           // record at most 5 seconds
const REC_HINT = "Optional · up to 5 seconds · uploading needs the reviewer PIN";
let recorder = null;
let recBlob = null;                // the finished recording
let recStopTimer, recTick;

if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
  $("recBtn").disabled = true;
  $("recStatus").textContent = "Recording needs a browser with microphone support (Chrome, Edge, Firefox).";
}

$("recBtn").addEventListener("click", async () => {
  // Second click while recording = stop early.
  if (recorder && recorder.state === "recording") return recorder.stop();

  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    return showMsg($("recStatus"), "Microphone not available. Allow microphone access and try again.", true);
  }

  const chunks = [];
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
  recorder.onstop = () => {
    clearTimeout(recStopTimer);
    clearInterval(recTick);
    stream.getTracks().forEach((t) => t.stop());            // turn the microphone off
    recBlob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
    $("recPlayback").src = URL.createObjectURL(recBlob);    // play it back
    $("recPlayRow").hidden = false;
    $("recBtn").classList.remove("recording");
    $("recBtn").textContent = "🎤 Record again";
    showMsg($("recStatus"), "Recorded. Play it back below; it is uploaded when you submit.");
  };

  recorder.start();
  const started = Date.now();
  $("recBtn").classList.add("recording");
  $("recBtn").textContent = "■ Stop";
  const tick = () => {
    const left = Math.max(0, Math.ceil((MAX_REC_MS - (Date.now() - started)) / 1000));
    showMsg($("recStatus"), `Recording… ${left} s left. Say the word clearly.`);
  };
  tick();
  recTick = setInterval(tick, 250);
  recStopTimer = setTimeout(() => recorder.state === "recording" && recorder.stop(), MAX_REC_MS);
});

function clearRecording() {
  recBlob = null;
  if ($("recPlayback").src) URL.revokeObjectURL($("recPlayback").src);
  $("recPlayback").removeAttribute("src");
  $("recPlayRow").hidden = true;
  $("recBtn").textContent = "🎤 Record pronunciation";
  showMsg($("recStatus"), REC_HINT);
}
$("recClear").addEventListener("click", clearRecording);

// Upload a recording for word `id` (POST /api/words/<id>/audio).
async function uploadRecording(id, blob) {
  const ext = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
  const form = new FormData();
  form.append("audio", blob, `recording.${ext}`);
  return asReviewer(async (headers) => {
    const res = await fetch(`/api/words/${id}/audio`, { method: "POST", body: form, headers });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || res.statusText);
    return data;
  });
}

// Submit a new word -> saved as "pending" (and its recording, if any).
$("wordForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const r = await postJSON("/api/words", {
      english: $("fEnglish").value,
      roman: $("fRoman").value,
      category: $("fCategory").value,
      dialect: $("fDialect").value,
    });
    let note = "";
    if (recBlob) {
      try {
        await uploadRecording(r.id, recBlob);
        note = " with a native recording";
      } catch (err) {
        note = ` (recording not saved: ${err.message})`;
      }
    }
    showMsg($("wordMsg"), `Saved as word #${r.id}${note}. Status: pending review.`);
    toast("Thank you! Sent for elder review.");
    $("wordForm").reset();
    $("fPreview").textContent = "";
    clearRecording();
    loadPending();
  } catch (err) {
    showMsg($("wordMsg"), err.message, true);
  }
});

// Elder Reviewer: pending words grouped by category, each group with
// "Approve all in this category".
async function loadPending() {
  const box = $("pendingList");
  try {
    const words = await getJSON("/api/words?status=pending");
    $("pendingCount").textContent = `${words.length} pending`;
    box.textContent = "";
    if (!words.length) {
      const ul = el("ul", "review-list");
      ul.append(el("li", "empty", "Nothing waiting for review 🎉"));
      box.append(ul);
      return;
    }

    // Group the words by category (the API already sorts by category).
    const groups = new Map();
    for (const w of words) {
      if (!groups.has(w.category)) groups.set(w.category, []);
      groups.get(w.category).push(w);
    }

    for (const [category, list] of groups) {
      const group = el("div", "cat-group");
      const head = el("div", "cat-head");
      head.append(el("h3", "", `${category} · ${list.length}`));
      const all = el("button", "btn green", "Approve all in this category");
      all.type = "button";
      all.addEventListener("click", () => approveCategory(category, all));
      head.append(all);
      const ul = el("ul", "review-list");
      for (const w of list) ul.append(pendingRow(w));
      group.append(head, ul);
      box.append(group);
    }
  } catch (e) {
    box.textContent = e.message;
  }
}

async function approveCategory(category, btn) {
  btn.disabled = true;
  try {
    const r = await asReviewer((h) => postJSON("/api/words/approve-all", { category }, h));
    toast(`${r.approved} “${category}” word${r.approved === 1 ? "" : "s"} approved.`);
    loadPending();
  } catch (e) {
    btn.disabled = false;
    toast(e.message);
  }
}

// One row of the review list. Built with textContent, so text typed by
// contributors is shown as plain text and can never run as HTML/JavaScript.
function pendingRow(w) {
  const li = el("li");
  const mayek = el("span", "mayek", w.mayek);
  mayek.lang = "mni";

  const info = el("span", "info");
  info.append(el("b", "", w.roman), el("div", "muted small", `${w.english} · ${w.dialect}`));
  li.append(mayek, info);

  // ▶ play the contributor's recording, so the elder can check it
  if (w.audio_url) {
    const play = el("button", "play", "▶");
    play.type = "button";
    play.setAttribute("aria-label", `Play recording of ${w.roman}`);
    play.addEventListener("click", () => playWord(w));
    li.append(play);
  }

  const btn = el("button", "btn green", "Approve");
  let approved = false;
  btn.addEventListener("click", async () => {
    // Second click: the word is approved, so "Try it" opens Translate.
    if (approved) return translateNow(w.english);

    btn.disabled = true;
    try {
      await asReviewer((h) => postJSON(`/api/words/${w.id}/approve`, {}, h));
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
  li.append(btn);
  return li;
}

// ---------------------------------------------------------------------------
// 5. PROGRESS: words known and lessons done (from the API),
//    weekly chart (this browser)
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
  try {
    const prog = await getJSON(`/api/progress/${USER_ID}`);
    $("statWords").textContent = prog.words_known;
    $("statLessons").textContent = prog.lessons_done;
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
    const day = el("div", "day" + (d.today ? " today" : ""));
    const col = el("div", "col");
    col.style.height = (d.count / max) * 80 + "%";   // 80%: leave room for labels
    day.append(el("span", "count", d.count ? String(d.count) : ""), col, el("span", "", d.label));
    chart.append(day);
  }
}

// ---------------------------------------------------------------------------
// 6. ABOUT: QR code of this site's own address (made in the browser by qr.js)
// ---------------------------------------------------------------------------
const siteLink = () => location.origin + "/";

function loadAbout() {
  const link = siteLink();
  $("qrLink").textContent = link;
  try {
    $("qrBox").innerHTML = QR.svg(link);     // SVG text made by qr.js, no user input
  } catch (e) {
    $("qrBox").textContent = e.message;
  }
  // 127.0.0.1 / localhost only work on this computer, so say so.
  const local = /^(localhost|127\.|0\.0\.0\.0|\[::1\])/.test(location.hostname);
  $("qrNote").hidden = !local;
}

$("copyLinkBtn").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(siteLink());
    toast("Link copied. Paste it in WhatsApp!");
  } catch {
    toast(siteLink());                       // clipboard blocked: show it instead
  }
});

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
