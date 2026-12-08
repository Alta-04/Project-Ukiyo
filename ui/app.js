// Project Ukiyo. Copyright (C) 2026 Roger E. SPDX-License-Identifier: GPL-3.0-only, with the additional permissions and terms in NOTICE.md
// Ukiyo launcher UI. Talks ONLY to launcher.py (window.pywebview.api); it never touches the camera, inputs or disk.
const $ = (s) => document.querySelector(s);
const api = () => window.pywebview && window.pywebview.api;
const mk = (tag, cls, text) => { const el = document.createElement(tag); if (cls) el.className = cls; if (text) el.textContent = text; return el; };
const NICE = (s) => String(s).replace(/_/g, " ");
const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
let games = [], playingId = null, sessionState = "idle", paused = false, feedCount = 0, studioOpen = false;

function toast(msg, ms = 5000) {
  const t = $("#toast"); t.textContent = msg; t.hidden = false;
  clearTimeout(toast.h); toast.h = setTimeout(() => (t.hidden = true), ms);
}
function show(view) {
  if (view !== "gestures" && studioOpen) closeStudio();
  for (const s of document.querySelectorAll("main > section")) s.hidden = s.id !== "view-" + view;
  for (const b of document.querySelectorAll("nav button")) b.classList.toggle("active", b.dataset.view === view);
  if (view === "games") loadGames();
  if (view === "settings") loadSettings();
  if (view === "gestures") loadGestures();
  if (view === "community") loadCommunity(false);
}
document.querySelectorAll("nav button").forEach((b) => (b.onclick = () => show(b.dataset.view)));

// ---- theme (light / dark), remembered in the app's settings
function applyTheme(t) {
  document.documentElement.dataset.theme = t; localStorage.setItem("ukiyo-theme", t);
  $("#theme-toggle").textContent = t === "dark" ? "Light mode" : "Dark mode";
}
$("#theme-toggle").onclick = () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  applyTheme(next); if (api()) api().set_settings({ theme: next });
};
applyTheme(document.documentElement.dataset.theme);

function checkRow(ok, text) { const li = mk("li", ok ? "ok" : "no"); li.append(mk("i"), mk("span", "", text)); return li; }
function renderChecks(el, st) {
  el.innerHTML = "";
  el.append(checkRow(st.models, st.models ? "Tracking models are on this PC" : "Tracking models still need downloading (from Google, once)"));
  el.append(checkRow(st.keyboard.ok, st.keyboard.ok ? "Keyboard and mouse output ready" : st.keyboard.message));
  el.append(checkRow(st.gamepad.ok, st.gamepad.ok ? "Virtual controller driver found"
    : "No virtual controller driver. Only games played with a controller, like Ghost of Tsushima, need one."));
}

// ---- buttons that open one of Ukiyo's known pages (data-link) or folders (data-open)
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-link], [data-open], [data-doc]");
  if (!b) return;
  const r = b.dataset.link ? await api().open_link(b.dataset.link)
    : b.dataset.doc ? await api().open_doc(b.dataset.doc) : await api().open_folder(b.dataset.open);
  if (!r.ok) toast(cap(r.error), 7000);
});

// ---- setup
async function checkSetup() {
  const st = await api().setup_status();
  if (!st.ready) { show("setup"); renderChecks($("#setup-checks"), st); $("#setup-driver").hidden = st.gamepad.ok; return false; }
  return true;
}
$("#setup-run").onclick = async () => {
  $("#setup-run").disabled = true; $("#setup-log").textContent = "Downloading…";
  const r = await api().run_setup();
  $("#setup-run").disabled = false;
  if (!r.ok) return toast(cap(r.error), 9000);
  if (await checkSetup()) show("games");
};

// ---- cover art drawn from the title, when there's no picture: an ink print, one of a few motifs
function hashOf(s) { let h = 2166136261; for (const c of s) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function rng(seed) { let s = seed || 1; return () => ((s = Math.imul(s ^ (s >>> 15), 1 | s) + 0x6d2b79f5) >>> 0) / 4294967296; }
const SVGNS = "http://www.w3.org/2000/svg";
function el(tag, attrs, parent) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.append(e); return e;
}
function inkArt(title) {
  const r = rng(hashOf(title)), W = 460, H = 215;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "xMidYMid slice", role: "img", "aria-label": "" });
  el("rect", { class: "bg", x: 0, y: 0, width: W, height: H }, svg);
  const motif = hashOf(title) % 3;
  const sunX = 60 + r() * 340, sunY = 40 + r() * 40, sunR = 18 + r() * 16;
  if (motif === 0) {                      // seigaiha: rows of overlapping waves under a sun
    el("circle", { class: "sun", cx: sunX, cy: sunY, r: sunR }, svg);
    const R = 26, top = 95 + r() * 20;
    for (let row = 0, y = top; y < H + R; row++, y += R * 0.55) {
      for (let x = (row % 2) * R - R; x < W + R; x += R * 2) {
        for (const k of [1, 0.68, 0.36]) el("circle", { class: k === 1 ? "paper" : "ink", cx: x, cy: y, r: R * k }, svg);
      }
    }
  } else if (motif === 1) {               // a mountain with a snow line, mist and a sun
    el("circle", { class: "sun", cx: sunX, cy: sunY + 10, r: sunR + 6 }, svg);
    const px = 140 + r() * 180, py = 48 + r() * 30, base = H - 30;
    const left = px - 190 - r() * 40, right = px + 190 + r() * 40;
    el("polygon", { class: "paper", points: `${left},${base} ${px - 14},${py} ${px + 14},${py} ${right},${base}` }, svg);
    const sy = py + 34, sl = px - 14 - (sy - py) * ((px - 14 - left) / (base - py)), sr = px + 14 + (sy - py) * ((right - px - 14) / (base - py));
    let d = `M${sl},${sy}`;
    for (let i = 1; i <= 6; i++) { const x = sl + ((sr - sl) * i) / 6; d += ` L${x - (sr - sl) / 12},${sy + (i % 2 ? 12 : 2)} L${x},${sy}`; }
    el("path", { class: "ink", d }, svg);
    for (let i = 0; i < 4; i++) {
      const y = base - 8 + i * 9, x0 = r() * 120, x1 = W - r() * 120;
      el("line", { class: "ink", x1: x0, y1: y, x2: x1, y2: y }, svg);
    }
  } else {                                // a moon over still water: rings and long strokes
    const cx = 80 + r() * 300, cy = 70 + r() * 30;
    el("circle", { class: "sun", cx, cy, r: 30 + r() * 14 }, svg);
    for (let i = 0; i < 9; i++) {
      const y = 132 + i * 10, half = 40 + i * 22 + r() * 30;
      el("line", { class: "ink", x1: Math.max(0, cx - half), y1: y, x2: Math.min(W, cx + half), y2: y }, svg);
    }
    for (let i = 0; i < 3; i++) el("path", { class: "ink", d: `M${30 + r() * 400},${20 + r() * 50} q6,-5 12,0 q6,-5 12,0` }, svg);
  }
  return svg;
}
function coverEl(g) {
  const fig = mk("figure", "cover");
  if (g.cover && g.cover.src) {
    const img = mk("img"); img.src = g.cover.src; img.alt = ""; fig.append(img);
  } else fig.append(inkArt(g.name));
  return fig;
}

// ---- games
const PLAYS_AS = { keyboard: "Keyboard and mouse", controller: "Xbox controller", network: "Sent to the game" };
async function loadGames() {
  games = await api().games();
  if (!Array.isArray(games)) { toast(cap(games.error || "couldn't list the games")); games = []; }
  const box = $("#games"); box.innerHTML = "";
  for (const g of games) box.append(gameTile(g));
  box.append(addTile());
}
function gameTile(g) {
  const el_ = mk("article", "tile game" + (g.error ? " broken" : "") + (g.id === playingId ? " playing" : ""));
  el_.dataset.id = g.id;
  el_.append(coverEl(g));
  const c = mk("div", "caption");
  c.append(mk("h3", "", g.name), mk("p", "about", g.error ? cap(g.error) : g.about || ""));
  const dl = mk("dl", "facts");
  const fact = (k, v, bad) => { dl.append(mk("dt", "", k)); dl.append(mk("dd", bad ? "bad" : "", v)); };
  fact("Plays as", PLAYS_AS[g.output] || g.output);
  if (g.needs.length) fact("Gestures", g.needs.map((n) => NICE(n) + (g.missing.includes(n) ? " (not recorded)" : "")).join(", "), g.missing.length > 0);
  if (g.optional.length) fact("Optional", g.optional.map((n) => NICE(n) + (g.optional_missing.includes(n) ? " (not recorded)" : "")).join(", "));
  if (!g.built_in) fact("Added by", "you");
  c.append(dl);
  const actions = mk("div", "actions");
  const playBtn = mk("button", "primary", g.id === playingId ? "Playing" : "Play");
  playBtn.disabled = !!g.error || (playingId && g.id !== playingId) || g.id === playingId;
  playBtn.onclick = () => play(g.id);
  const help = mk("button", "", "Controls"); help.disabled = !g.help;
  help.onclick = () => { $("#help-title").textContent = g.name; $("#help-text").textContent = g.help; $("#help-dialog").showModal(); };
  const more = mk("button", "", "More"); more.setAttribute("aria-label", "More options for " + g.name);
  more.onclick = () => openMore(g);
  actions.append(playBtn, help, more); c.append(actions); el_.append(c);
  return el_;
}
function addTile() {
  const b = mk("button", "tile add-tile"); b.type = "button";
  const plus = mk("div", "plus"); plus.append(mk("span", "", "+"));
  const c = mk("div", "caption");
  c.append(mk("h3", "", "Add a game"), mk("p", "", "Pick a game script (.py): one you made with an AI, or one someone shared."));
  b.append(plus, c); b.onclick = addGame; return b;
}
async function addGame() {
  let r = await api().add_game(null);
  if (r.cancelled) return;
  if (r.conflict) {
    if (!confirm(r.error)) return;
    r = await api().add_game(r.path);
  }
  if (!r.ok) return toast(cap(r.error), 9000);
  const n = (r.flags || []).length;
  toast(r.same ? "That script is already in your games."
    : `Added ${r.name}.` + (n ? ` Ukiyo spotted ${n === 1 ? "one thing" : n + " things"} in it worth a look: you'll see ${n === 1 ? "it" : "them"} before it first plays.` : ""), n ? 9000 : 5000);
  loadGames();
}
$("#help-close").onclick = () => $("#help-dialog").close();
$("#games-folder").onclick = () => api().open_folder("games");
$("#kit-save").onclick = async () => {
  const r = await api().save_ai_kit();
  if (r.cancelled) return;
  toast(r.ok ? `Saved the AI kit to ${r.path}` : cap(r.error), 7000);
};
$("#kit-folder").onclick = async () => { const r = await api().open_ai_kit_folder(); if (!r.ok) toast(cap(r.error)); };
$("#kit-prompt").onclick = async () => {
  const r = await api().copy_prompt();
  toast(r.ok ? "Copied. Paste it into your AI chat and fill in the part about your game." : cap(r.error), 6000);
};
$("#kit-add").onclick = addGame;

// More: picture, script, remove
let moreGame = null;
function openMore(g) {
  moreGame = g;
  $("#more-title").textContent = g.name;
  const src = g.cover && g.cover.source;
  $("#more-cover-note").textContent =
    src === "yours" ? "The picture is one you chose."
    : src === "steam" ? "The picture comes from the game's Steam store page. Artwork belongs to its owners."
    : src === "steamgriddb" ? "The picture comes from SteamGridDB. Artwork belongs to its owners."
    : "No picture found, so Ukiyo drew one from the game's name.";
  $("#more-auto").hidden = src !== "yours" && !!src;           // an online picture is already the automatic one
  $("#more-auto").textContent = src === "yours" ? "Use the automatic picture" : "Look for artwork online again";
  $("#more-remove").hidden = g.built_in;
  $("#more-share").hidden = g.built_in;
  $("#more-dialog").showModal();
}
$("#more-close").onclick = () => $("#more-dialog").close();
$("#more-rename").onclick = () => {
  $("#more-dialog").close();
  $("#rename-input").value = moreGame.name;
  $("#rename-note").textContent = moreGame.name !== moreGame.script_name
    ? `The script calls it ${moreGame.script_name}. Clear the name to go back to that.`
    : "Only the card changes: the script stays as it is. To find new artwork for the new name, use More, Look for artwork online again.";
  $("#rename-dialog").showModal(); $("#rename-input").select();
};
$("#rename-cancel").onclick = () => $("#rename-dialog").close();
$("#rename-form").onsubmit = async (e) => {
  e.preventDefault();
  const r = await api().rename_game(moreGame.id, $("#rename-input").value);
  $("#rename-dialog").close();
  if (!r.ok) return toast(cap(r.error));
  toast(r.reset ? `Back to its own name, ${r.name}.` : `Renamed to ${r.name}.`);
  loadGames();
};
$("#more-picture").onclick = async () => {
  const r = await api().choose_cover(moreGame.id);
  if (r.cancelled) return;
  if (!r.ok) return toast(cap(r.error));
  $("#more-dialog").close(); loadGames();
};
$("#more-auto").onclick = async () => {
  const r = await api().reset_cover(moreGame.id);
  if (!r.ok) return toast(cap(r.error));
  $("#more-dialog").close();
  toast(r.online ? "Looking for artwork…" : "Online artwork is off in Settings, so Ukiyo draws one.");
  loadGames();
};
$("#more-open").onclick = async () => { const r = await api().open_script(moreGame.id); if (!r.ok) toast(cap(r.error)); };
$("#more-share").onclick = () => {
  $("#more-dialog").close();
  $("#share-name").textContent = moreGame.name;
  $("#share-dialog").showModal();
};
$("#share-cancel").onclick = () => $("#share-dialog").close();
$("#share-go").onclick = async () => {
  const r = await api().share_game(moreGame.id);
  $("#share-dialog").close();
  if (!r.ok) { toast(cap(r.error), 9000); return; }
  toast("Copied, and GitHub is opening. Paste the script into the box The script (Ctrl+V), tick the boxes, press Create.", 12000);
};
$("#more-remove").onclick = async () => {
  if (!confirm(`Remove ${moreGame.name} from Ukiyo? The script is moved to user\\removed_games, not deleted.`)) return;
  const r = await api().remove_game(moreGame.id);
  if (!r.ok) return toast(cap(r.error));
  $("#more-dialog").close(); toast(`Removed. The script is kept in ${r.kept}.`, 7000); loadGames();
};

// ---- play
let pendingPlay = null;
async function play(id, accepted = false, dontAsk = false) {
  const r = await api().play(id, accepted, dontAsk);
  if (r.warn) {
    pendingPlay = id;
    $("#warn-title").textContent = "Before you play " + r.name;
    $("#warn-text").textContent = r.warn; $("#warn-skip").checked = false;
    fillFlags($("#warn-flags"), r.flags || []); $("#warn-flags-wrap").hidden = !(r.flags || []).length;
    return $("#warn-dialog").showModal();
  }
  if (r.missing) {
    missingName = r.missing[0];
    $("#missing-text").textContent = `${r.name} uses ${r.missing.length > 1 ? "gestures" : "a gesture"} you haven't recorded yet: `
      + r.missing.map(NICE).join(", ") + ". Record " + (r.missing.length > 1 ? "them" : "it") + " once and every game can use it.";
    return $("#missing-dialog").showModal();
  }
  if (!r.ok) return toast(cap(r.error), 9000);
  playingId = r.id; $("#session-title").textContent = r.game; $("#feed").innerHTML = ""; $("#output").textContent = "";
  feedCount = 0; setState("starting"); show("playing");
}
$("#warn-cancel").onclick = () => $("#warn-dialog").close();
$("#warn-ok").onclick = () => { $("#warn-dialog").close(); play(pendingPlay, true, $("#warn-skip").checked); };
let missingName = null;
$("#missing-cancel").onclick = () => $("#missing-dialog").close();
$("#missing-ok").onclick = async () => {
  $("#missing-dialog").close(); show("gestures");
  if (!studioOpen && !(await openStudio())) return;
  setRecordMode(null); $("#st-name").value = missingName;
};

// ---- playing
// Calibrate counts down first: you click it at the PC, then need time to step back into your play spot.
const CALIBRATE_DELAY = 5;
let calTimer = null;
$("#btn-calibrate").onclick = () => {
  if (calTimer) { clearInterval(calTimer); calTimer = null; $("#btn-calibrate").textContent = "Calibrate"; setState(sessionState); return; }
  let left = CALIBRATE_DELAY;
  const tick = () => {
    if (left <= 0) { clearInterval(calTimer); calTimer = null; $("#btn-calibrate").textContent = "Calibrate"; api().control("calibrate"); setState(sessionState); return; }
    $("#btn-calibrate").textContent = `Cancel (${left})`;
    $("#session-hint").textContent = `Step back so your whole body is in view and stand still. Calibrating in ${left}…`;
    left -= 1;
  };
  tick(); calTimer = setInterval(tick, 1000);
};
$("#btn-stop").onclick = () => { api().control("stop"); $("#btn-stop").disabled = true; $("#session-hint").textContent = "Stopping…"; };
$("#btn-pause").onclick = () => api().control(paused ? "resume" : "pause");
function setState(state, error) {
  sessionState = state;
  if (calTimer && state !== "running") { clearInterval(calTimer); calTimer = null; $("#btn-calibrate").textContent = "Calibrate"; }
  const p = $("#session-state");
  p.textContent = { idle: "Not running", starting: "Starting", running: "Running", paused: "Paused", stopped: "Stopped", error: "Problem" }[state] || state;
  p.className = "tag " + state;
  paused = state === "paused"; $("#btn-pause").textContent = paused ? "Resume" : "Pause";
  const live = state === "running" || state === "paused";
  $("#btn-calibrate").disabled = $("#btn-pause").disabled = !live;
  $("#btn-stop").disabled = !(live || state === "starting");
  $("#session-hint").textContent = error ? "Problem: " + error
    : state === "starting" ? "Starting the camera and tracking. A camera window opens in a moment."
    : state === "running" ? "Stand where you play, whole body in view, and calibrate: hold the game's calibrate gesture with both hands, or press Calibrate here (you get 5 seconds to step back). Then click into the game window."
    : state === "paused" ? "Paused. Every key and button has been let go."
    : state === "stopped" ? "Game over. Every key and button has been let go." : "Pick a game to start.";
  const live2 = state === "starting" || live;
  const now = $("#now"); now.classList.toggle("off", !live2);
  now.querySelector("span").textContent = live2 ? "Playing " + ($("#session-title").textContent || "") : "Nothing playing";
  if (!live2 && playingId) { playingId = null; if (!$("#view-games").hidden) loadGames(); }
}
function chips(el_, items, empty = "Nothing yet") {
  el_.innerHTML = "";
  if (!items.length) { el_.append(mk("span", "none", empty)); return; }
  items.forEach((i) => el_.append(mk("span", "", NICE(i))));
}
function feed(text) {
  const li = document.createElement("li"), t = mk("time", "", new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }));
  li.append(t, mk("span", "", NICE(text)));
  const f = $("#feed"); f.prepend(li); if (++feedCount > 60) f.lastChild.remove();
}
function output(line) {
  const o = $("#output"); const lines = (o.textContent ? o.textContent.split("\n") : []).concat(line).slice(-80);
  o.textContent = lines.join("\n"); o.scrollTop = o.scrollHeight;
}

// ---- gestures: the player's own hand poses
let recordAppend = null, myGestures = [];
const BONES = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],
  [15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
const gestureLabel = (g) => (g === "ILoveYou" ? "I love you" : cap(NICE(g)));
function slugName(text) {
  return text.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").replace(/^[^a-z]+/, "").slice(0, 24);
}
function drawHand(box, hand) {
  const svg = box.querySelector("svg"); svg.replaceChildren();
  const seen = box.querySelector(".seen");
  box.classList.toggle("match", !!(hand && hand.custom));
  if (!hand) { seen.className = "seen"; seen.textContent = "Not in view"; return; }
  const pts = hand.points.map(([x, y]) => [x * 4 / 3, y]);          // camera is 4:3; keep the hand's real shape
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const k = 80 / Math.max(x1 - x0, y1 - y0, 1e-6), ox = 50 - ((x0 + x1) / 2) * k, oy = 50 - ((y0 + y1) / 2) * k;
  const P = pts.map(([x, y]) => [x * k + ox, y * k + oy]);
  for (const [a, b] of BONES) el("line", { x1: P[a][0], y1: P[a][1], x2: P[b][0], y2: P[b][1] }, svg);
  for (const [x, y] of P) el("circle", { cx: x, cy: y, r: 1.8 }, svg);
  if (hand.custom) {
    seen.className = "yours";
    seen.textContent = `Yours: ${NICE(hand.custom)}, ${hand.match}% match`
      + (hand.builtin ? ` (built-in sees ${gestureLabel(hand.builtin)})` : "");
  }
  else { seen.className = "seen"; seen.textContent = hand.builtin ? `Built-in: ${gestureLabel(hand.builtin)}` : "No gesture"; }
}
async function loadGestures() {
  const r = await api().gestures();
  const box = $("#st-list"); box.innerHTML = "";
  if (!r.ok) { box.append(mk("p", "empty", cap(r.error))); return; }
  myGestures = r.gestures;
  $("#st-builtin").textContent = r.builtin.map(gestureLabel).join(", ") + ". These always work and need no recording.";
  const wanted = $("#st-wanted"); wanted.innerHTML = ""; $("#st-wanted-wrap").hidden = !r.wanted.length;
  for (const w of r.wanted) {
    const li = mk("li"); li.append(mk("span", "", `${NICE(w.name)}, for ${w.used_by.join(", ")}`));
    const b = mk("button", "", "Record"); b.onclick = async () => {
      if (!studioOpen && !(await openStudio())) return;
      setRecordMode(null); $("#st-name").value = w.name; };
    li.append(b); wanted.append(li);
  }
  if (!myGestures.length) { box.append(mk("p", "empty", "You haven't recorded any gestures yet. Open the camera to make one.")); return; }
  for (const g of myGestures) {
    const t = mk("article", "tile"); t.append(mk("h3", "", NICE(g.name)));
    if (g.error) { t.append(mk("p", "note", cap(g.error))); }
    else {
      const dl = mk("dl", "facts");
      dl.append(mk("dt", "", "In scripts"), mk("dd", "", `"${g.name}"`), mk("dt", "", "Snapshots"), mk("dd", "", String(g.samples)),
                mk("dt", "", "Recorded"), mk("dd", "", g.created || "–"), mk("dt", "", "Used by"), mk("dd", "", g.used_by.join(", ") || "no game yet"));
      t.append(dl);
      const tol = mk("select", "tol");
      [["strict", "Strict matching"], ["normal", "Normal matching"], ["loose", "Loose matching"]].forEach(([v, l]) => tol.add(new Option(l, v)));
      tol.value = g.tolerance; tol.setAttribute("aria-label", "How closely your hand must match " + NICE(g.name));
      tol.title = "Strict: fewer accidental matches. Loose: matches more easily.";
      tol.onchange = async () => { const x = await api().set_gesture_tolerance(g.name, tol.value); toast(x.ok ? "Saved" : cap(x.error)); };
      t.append(tol);
    }
    const row = mk("div", "actions"), more = mk("button", "", "Add snapshots"), del = mk("button", "", "Delete");
    more.disabled = !!g.error;
    more.onclick = async () => { if (!studioOpen && !(await openStudio())) return; setRecordMode(g); };
    del.onclick = async () => {
      const users = g.used_by.length ? ` ${g.used_by.join(", ")} will stop reacting to it.` : "";
      if (!confirm(`Delete the ${NICE(g.name)} gesture?${users}`)) return;
      const x = await api().delete_gesture(g.name); if (!x.ok) toast(cap(x.error)); loadGestures(); };
    row.append(more, del); t.append(row); box.append(t);
  }
}
function setRecordMode(g) {
  recordAppend = g || null;
  $("#st-form-title").textContent = g ? `Add snapshots to ${NICE(g.name)}` : "Record a new gesture";
  $("#st-name").value = g ? g.name : ""; $("#st-name").disabled = !!g;
  $("#st-record").textContent = g ? "Record more" : "Record";
  $("#studio").scrollIntoView({ block: "nearest" });
}
async function openStudio() {
  const r = await api().studio_start();
  if (!r.ok) { toast(cap(r.error)); return false; }
  studioOpen = true; $("#studio").hidden = false; $("#st-toggle").textContent = "Close the camera"; $("#st-toggle").className = "";
  setRecordMode(null); return true;
}
function closeStudio() {
  studioOpen = false; if (api()) api().studio_stop();
  $("#studio").hidden = true; $("#st-toggle").textContent = "Open the camera"; $("#st-toggle").className = "primary";
  $("#st-live").hidden = true; $("#st-record").disabled = false;
  for (const box of document.querySelectorAll(".hand-box")) drawHand(box, null);
}
$("#st-toggle").onclick = () => (studioOpen ? closeStudio() : openStudio());
$("#st-form").onsubmit = async (e) => {
  e.preventDefault();
  const name = recordAppend ? recordAppend.name : slugName($("#st-name").value);
  if (!recordAppend) {
    if (name.length < 2) return toast("Give the gesture a name of at least two letters.");
    if (myGestures.some((g) => g.name === name)) return toast(`You already have a gesture called ${NICE(name)}. Use Add snapshots on it, or pick another name.`);
  }
  const r = await api().studio_record(name, $("#st-hand").value, !!recordAppend);
  if (!r.ok) return toast(cap(r.error));
  $("#st-record").disabled = true; $("#st-live").hidden = false; $("#st-bar").style.width = "0";
};
function onStudio(e) {
  for (const box of document.querySelectorAll(".hand-box")) drawHand(box, e.hands.find((h) => h.hand === box.dataset.hand));
  if (e.phase === "countdown") {
    $("#st-count").textContent = Math.ceil(e.countdown); $("#st-phase").textContent = "Get ready"; $("#st-bar").style.width = "0";
  } else if (e.phase === "recording") {
    $("#st-count").textContent = "●"; $("#st-bar").style.width = Math.round(e.progress * 100) + "%";
    $("#st-phase").textContent = e.collected ? `Hold it, ${e.collected} snapshots` : "Show your hand to the camera";
  }
}
function studioDone(ok, message) {
  $("#st-live").hidden = true; $("#st-record").disabled = false; toast(message, ok ? 6000 : 9000);
  if (ok) { setRecordMode(null); loadGestures(); }
}

// ---- developers (beta): Ukiyo's code
$("#dev-save").onclick = async () => {
  const r = await api().save_dev_kit();
  if (r.cancelled) return;
  toast(r.ok ? `Saved Ukiyo's code to ${r.path}` : cap(r.error), 7000);
};
$("#dev-open").onclick = async () => { const r = await api().open_dev_kit_folder(); if (!r.ok) toast(cap(r.error)); };
$("#dev-starter").onclick = async () => {
  const r = await api().add_godot_starter();
  if (!r.ok) return toast(cap(r.error), 9000);
  toast(r.same ? "The starter game is already in your games." : `Added ${r.name} to your games.`);
};

// ---- community: scripts shared by other players
function fillFlags(ul, flags, onPick) {
  ul.innerHTML = "";
  for (const f of flags) {
    const li = mk("li"); li.append(mk("span", "ln", f.line ? "Line " + f.line : ""), mk("span", "", cap(f.text)));
    if (onPick && f.line) { li.tabIndex = 0; li.onclick = () => onPick(f.line); li.onkeydown = (e) => { if (e.key === "Enter") onPick(f.line); }; }
    ul.append(li);
  }
}
let community = [], cmBusy = false, canReport = false;
async function loadCommunity(refresh) {
  const status = $("#cm-status"), list = $("#cm-list"), empty = $("#cm-empty");
  status.textContent = refresh ? "Getting the list…" : (community.length ? "" : "Getting the list…");
  const r = await api().community_list(refresh);
  status.textContent = ""; empty.hidden = true; $("#cm-to-settings").hidden = true;
  if (!r.ok) {
    community = []; list.innerHTML = ""; empty.hidden = false;
    if (r.no_url) {
      $("#cm-empty-text").textContent = "The shared list isn't online yet. If someone gave you the address of a list, add it in Settings, under Scripts you add.";
      $("#cm-to-settings").hidden = false;
    } else $("#cm-empty-text").textContent = cap(r.error || "couldn't get the list") + ".";
    return;
  }
  community = r.scripts; canReport = !!r.can_report;
  list.innerHTML = "";
  for (const e of community) list.append(communityTile(e));
  if (!community.length) { empty.hidden = false; $("#cm-empty-text").textContent = "Nobody has shared a script on this list yet."; }
  const host = (() => { try { const u = new URL(r.url); return u.protocol === "file:" ? "a list on this PC" : u.host; } catch { return r.url; } })();
  status.textContent = `${community.length} ${community.length === 1 ? "script" : "scripts"} from ${host}`
    + (r.skipped ? `, ${r.skipped} skipped because ${r.skipped === 1 ? "its entry is" : "their entries are"} broken` : "") + ".";
}
function communityTile(e) {
  const t = mk("article", "tile game shared" + (e.status !== "available" ? " have" : ""));
  t.dataset.cid = e.id;
  t.append(coverEl({ name: e.game || e.name }));
  const c = mk("div", "caption");
  c.append(mk("h3", "", e.name), mk("p", "about", e.about || ""));
  const dl = mk("dl", "facts");
  const fact = (k, v, bad) => { if (!v) return; dl.append(mk("dt", "", k)); dl.append(mk("dd", bad ? "bad" : "", v)); };
  fact("For", e.game && e.game !== e.name ? e.game : "");
  fact("By", e.author || "someone who didn't say");
  fact("Plays as", PLAYS_AS[e.output] || e.output);
  fact("Version", e.status === "update" ? `${e.version} (you have ${e.installed_version || "an older one"})` : e.version);
  if (e.needs_gestures.length) fact("Gestures", e.needs_gestures.map(NICE).join(", "));
  if (e.too_new) fact("Needs", "a newer Ukiyo", true);
  c.append(dl);
  const a = mk("div", "actions");
  const label = e.too_new ? "Needs a newer Ukiyo" : e.status === "installed" ? "Installed" : e.status === "update" ? "Update" : "Install";
  const inst = mk("button", "primary", label);
  inst.disabled = e.too_new || e.status === "installed";
  inst.onclick = () => installCommunity(e.id, false);
  const view = mk("button", "", "View code"); view.onclick = () => viewCode(e.id);
  a.append(inst, view);
  if (canReport) {
    const rep = mk("button", "", "Report"); rep.setAttribute("aria-label", "Report " + e.name);
    rep.title = "Opens the report form on GitHub. Three reports from different people hide a script.";
    rep.onclick = async () => {
      const r = await api().report_script(e.id);
      toast(r.ok ? "GitHub is opening with the report form filled in: pick a reason and press Create." : cap(r.error), 9000);
    };
    a.append(rep);
  }
  c.append(a); t.append(c);
  return t;
}
let codeFor = null;
async function viewCode(cid, flagsFromInstall) {
  const e = community.find((x) => x.id === cid); if (!e) return;
  codeFor = cid;
  $("#code-title").textContent = e.name; $("#code-sub").textContent = "Downloading…";
  $("#code-view").textContent = ""; $("#code-flags").innerHTML = ""; $("#code-install").hidden = true;
  if (!$("#code-dialog").open) $("#code-dialog").showModal();
  const r = await api().community_code(cid);
  if (codeFor !== cid) return;
  if (!r.ok) { $("#code-sub").textContent = cap(r.error); return; }
  const flags = r.flags, view = $("#code-view"), flagged = new Set(flags.map((f) => f.line));
  for (const [i, line] of r.code.replace(/\r\n?/g, "\n").split("\n").entries()) {
    const s = mk("span", "line" + (flagged.has(i + 1) ? " flag" : "")); s.id = "code-l" + (i + 1); s.textContent = line || " "; view.append(s);
  }
  fillFlags($("#code-flags"), flags, (n) => { const l = $("#code-l" + n); if (l) l.scrollIntoView({ block: "center" }); });
  $("#code-flags-wrap").hidden = !flags.length;
  $("#code-sub").textContent = r.problem ? "Ukiyo can't use this script: " + r.problem + "."
    : flags.length ? `Ukiyo spotted ${flags.length === 1 ? "one thing" : flags.length + " things"} worth a look before you install it.`
    : "Nothing unusual spotted. That's a quick check, not a promise: read it, or ask an AI to.";
  $("#code-dialog").classList.toggle("flagged", flags.length > 0);
  const inst = $("#code-install");
  inst.hidden = !!r.problem || e.status === "installed" || e.too_new;
  inst.textContent = flags.length ? (e.status === "update" ? "Update anyway" : "Install anyway") : (e.status === "update" ? "Update" : "Install");
  inst.onclick = () => { $("#code-dialog").close(); installCommunity(cid, true); };
}
$("#code-close").onclick = () => { codeFor = null; $("#code-dialog").close(); };
async function installCommunity(cid, accepted) {
  if (cmBusy) return; cmBusy = true;
  const btn = document.querySelector(`.shared[data-cid="${CSS.escape(cid)}"] .primary`);
  if (btn) { btn.disabled = true; btn.textContent = "Installing…"; }
  let r;
  try { r = await api().community_install(cid, accepted); } finally { cmBusy = false; }
  if (r.confirm) { await loadCommunity(false); return viewCode(cid); }
  if (!r.ok) { toast(cap(r.error), 9000); return loadCommunity(false); }
  toast(r.updated ? `Updated ${r.name}. The old copy is kept in ${r.kept}.` : `Installed ${r.name}. It's in your games now.`, 7000);
  loadCommunity(false);
}
$("#cm-refresh").onclick = () => loadCommunity(true);
$("#cm-to-settings").onclick = () => { show("settings"); setTimeout(() => $("#set-community").focus(), 50); };

// ---- settings
async function loadSettings() {
  const s = await api().settings();
  if (s.theme === "light" || s.theme === "dark") applyTheme(s.theme);
  $("#set-overlay").checked = s.show_overlay; $("#set-camera-window").checked = s.camera_window;
  $("#set-overlay-camera").checked = s.overlay_camera; $("#set-overlay-camera").disabled = !s.show_overlay;
  $("#set-camera").value = String(s.camera); $("#set-covers").checked = s.online_covers;
  $("#set-warn").checked = !s.skip_import_warning;
  $("#set-community").value = s.community_url || "";
  $("#set-sgdb").value = ""; $("#set-sgdb").placeholder = s.steamgriddb_key_set ? "A key is saved. Paste a new one to replace it, or clear with a space" : "Paste your own key for better artwork";
  const st = await api().setup_status(); renderChecks($("#settings-checks"), st);
  $("#about-version").textContent = `Project Ukiyo ${st.version} (core ${st.core}, script API ${st.api}), by Roger E.`;
  $("#set-folder").textContent = st.data === st.folder ? st.folder : `${st.folder} (your things: ${st.data})`;
  const notes = $("#settings-notes"); notes.innerHTML = "";
  for (const n of st.notes || []) {
    const li = mk("li", "", n.text);
    if (n.open) { const b = mk("button", "quiet", "Open the folder"); b.dataset.open = n.open; li.append(" ", b); }
    notes.append(li);
  }
  const un = await api().uninstall_info();
  $("#un-open").disabled = !un.can;
  if (!un.can) $("#un-intro").textContent = "You're running Ukiyo from its source code, so there's nothing to uninstall here.";
  $("#un-list").innerHTML = ""; for (const path of un.remove || []) $("#un-list").append(mk("li", "", path));
}

// ---- backup and uninstall
$("#set-backup").onclick = async () => {
  const r = await api().save_backup();
  if (r.cancelled) return;
  toast(r.ok ? `Saved your games, gestures and settings to ${r.path}` : cap(r.error), 8000);
};
$("#un-open").onclick = () => { $("#un-backup").checked = true; $("#uninstall-dialog").showModal(); };
$("#un-cancel").onclick = () => $("#uninstall-dialog").close();
$("#un-ok").onclick = async () => {
  if ($("#un-backup").checked) {
    const b = await api().save_backup();
    if (b.cancelled) return;                                    // stay in the dialog: nothing has been removed
    if (!b.ok) return toast("Couldn't save the backup, so nothing was removed: " + b.error, 9000);
    toast(`Saved your backup to ${b.path}`, 4000);
  }
  const r = await api().uninstall();
  if (!r.ok) return toast(cap(r.error), 9000);
  $("#uninstall-dialog").close();
  document.body.innerHTML = '<main class="goodbye"><h1>Ukiyo is uninstalling</h1><p class="lede">This window closes in a moment and Ukiyo removes itself. Thanks for playing.</p></main>';
};
const saveSetting = async (changes, msg = "Saved") => { const r = await api().set_settings(changes); toast(r.ok ? msg : cap(r.error)); };
$("#set-overlay").onchange = (e) => { $("#set-overlay-camera").disabled = !e.target.checked; saveSetting({ show_overlay: e.target.checked }); };
$("#set-overlay-camera").onchange = (e) => saveSetting({ overlay_camera: e.target.checked });
$("#set-camera-window").onchange = (e) => saveSetting({ camera_window: e.target.checked });
$("#set-camera").onchange = (e) => saveSetting({ camera: Number(e.target.value) }, "Saved. It's used the next time you press Play.");
$("#set-covers").onchange = (e) => saveSetting({ online_covers: e.target.checked });
$("#set-warn").onchange = (e) => saveSetting({ skip_import_warning: !e.target.checked });
$("#set-community").onchange = async (e) => {
  const r = await api().set_settings({ community_url: e.target.value.trim() });
  if (!r.ok) return toast(cap(r.error), 9000);
  e.target.value = r.community_url || ""; community = [];
  toast(r.community_url ? "Saved. The Community page now shows that list." : "Saved. The Community page shows Ukiyo's own list.");
};
$("#set-sgdb").onchange = async (e) => {
  if (!e.target.value) return;
  await saveSetting({ steamgriddb_key: e.target.value }, e.target.value.trim() ? "Key saved. Use the automatic picture on a card to look again." : "Key removed");
  loadSettings();
};

// ---- events pushed from launcher.py
window.ukiyoEvent = (e) => {
  switch (e.event) {
    case "state": if (e.state === "starting") $("#driver-notice").hidden = true;
      if (e.game) $("#session-title").textContent = e.game; if (e.id) playingId = e.state === "stopped" || e.state === "error" ? null : e.id;
      setState(e.state, e.error);
      if (e.state === "error") toast(cap(e.error), 12000);
      if (!$("#view-games").hidden) loadGames(); break;
    case "status": chips($("#active"), e.active, "Still"); chips($("#hands-now"), Object.entries(e.gestures).map(([h, l]) => h + ": " + l), "No gesture");
      $("#fps").textContent = `${e.calibrated ? "Calibrated" : "Not calibrated yet"}, ${e.fps} frames a second`; break;
    case "action": feed(e.action); break;
    case "calibrated": toast("Calibrated"); break;
    case "quit_requested": toast("Quit gesture held. Stopping."); break;
    case "warning": toast(e.message, 9000); if (e.kind === "controller") $("#driver-notice").hidden = false; break;
    case "output": output(e.line); break;
    case "cover": { const card = document.querySelector(`.game[data-id="${CSS.escape(e.id)}"] .cover`);
      const g = games.find((x) => x.id === e.id);
      if (card && g) { g.cover = e.cover; card.replaceWith(coverEl(g)); } break; }
    case "theme": if (e.theme) applyTheme(e.theme); break;
    case "setup_log": $("#setup-log").textContent = e.message; break;
    case "studio": if (studioOpen) onStudio(e); break;
    case "studio_saved": studioDone(true, `Saved ${NICE(e.name)} (${e.samples} snapshots). Hold the pose to see the match.`
      + (e.looks_like ? ` Ukiyo also sees this pose as the built-in ${gestureLabel(e.looks_like)}, so in games ${NICE(e.name)} takes its place when it matches.` : "")); break;
    case "studio_failed": studioDone(false, cap(e.error)); break;
    case "studio_state": if (e.state !== "running" && studioOpen) { closeStudio(); if (e.error) toast("The camera stopped: " + e.error, 9000); } break;
  }
};

// ---- boot
async function boot() {
  setState("idle"); chips($("#active"), [], "Still"); chips($("#hands-now"), [], "No gesture");
  api().settings().then((s) => { if (s.theme === "light" || s.theme === "dark") applyTheme(s.theme); });
  if (await checkSetup()) show("games");
}
if (api()) boot(); else window.addEventListener("pywebviewready", boot);
