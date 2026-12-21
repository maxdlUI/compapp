// Repline for Windows: the main app window plus an optional in-game overlay.
const { app, BrowserWindow, shell, Menu, ipcMain, screen, globalShortcut, Notification, dialog, nativeTheme } = require("electron");
const path = require("path");
const fs = require("fs");
const { execFile } = require("child_process");

if (!app.requestSingleInstanceLock()) app.quit();

/* ---------- Automatic updates ----------
   The installed app asks repline.pages.dev/download/win/latest.yml for the newest version (on start and every 6 hours),
   downloads the installer in the background and installs it on the next restart (or right away from the banner). */
let autoUpdater = null;
try { ({ autoUpdater } = require("electron-updater")); } catch (e) { autoUpdater = null; }
let updState = { state: "idle" };
const updOn = () => !!(autoUpdater && app.isPackaged);
function sendUpd() { if (win) win.webContents.send("update:state", { ...updState, current: app.getVersion(), enabled: updOn() }); }
// Small log in %APPDATA%/Repline/updates.log (kept under ~200 KB) to help with support questions.
function ulog(...a) {
  try {
    const f = path.join(app.getPath("userData"), "updates.log");
    if (fs.existsSync(f) && fs.statSync(f).size > 200000) fs.renameSync(f, f + ".old");
    fs.appendFileSync(f, `${new Date().toISOString()} ${a.map((x) => (x && x.stack) || String(x)).join(" ")}\n`);
  } catch (e) {}
}
function setupUpdates() {
  if (!updOn()) return;
  autoUpdater.logger = { info: ulog, warn: ulog, error: ulog, debug: () => {} };
  ulog("Repline", app.getVersion(), "update checks on");
  autoUpdater.autoDownload = true;
  autoUpdater.autoInstallOnAppQuit = true;
  autoUpdater.disableDifferentialDownload = true;
  autoUpdater.on("checking-for-update", () => { if (updState.state !== "ready") { updState = { state: "checking" }; sendUpd(); } });
  autoUpdater.on("update-available", (i) => { updState = { state: "downloading", version: i.version, progress: 0 }; sendUpd(); });
  autoUpdater.on("update-not-available", () => { updState = { state: "latest", at: Date.now() }; sendUpd(); });
  autoUpdater.on("download-progress", (p) => { updState = { ...updState, state: "downloading", progress: Math.round(p.percent || 0) }; sendUpd(); });
  autoUpdater.on("update-downloaded", (i) => { updState = { state: "ready", version: i.version }; sendUpd(); });
  autoUpdater.on("error", () => { if (updState.state !== "ready") { updState = { state: "error", version: updState.version || null }; sendUpd(); } });
  const check = () => { if (updState.state !== "ready" && updState.state !== "downloading") autoUpdater.checkForUpdates().catch((e) => ulog("check failed", e)); };
  // Using an old version isn't allowed: check right at start and every 30 minutes, the app then asks to update.
  setTimeout(check, 1500);
  setInterval(check, 30 * 60 * 1000);
}
ipcMain.handle("update:get", () => ({ ...updState, current: app.getVersion(), enabled: updOn() }));
ipcMain.handle("update:check", () => { if (updOn() && updState.state !== "ready" && updState.state !== "downloading") autoUpdater.checkForUpdates().catch((e) => ulog("check failed", e)); return true; });
ipcMain.handle("update:install", () => { if (updOn() && updState.state === "ready") setImmediate(() => autoUpdater.quitAndInstall(true, true)); return true; });

/* ---------- Overlay settings (saved in the user's app data folder) ---------- */
const DEFAULTS = { enabled: true, position: "tl", x: null, y: null, size: "m", opacity: 0.92, hotkeys: true, look: "smoked" }; // look = Profile -> Appearance (1.54.0)
const SIZES = { s: 0.85, m: 1, l: 1.2 };
const BASE = { w: 380, h: 112 };
const MARGIN = 24;
let settingsFile = null;
let overlaySettings = { ...DEFAULTS };
function loadSettings() {
  settingsFile = path.join(app.getPath("userData"), "overlay.json");
  try { overlaySettings = { ...DEFAULTS, ...JSON.parse(fs.readFileSync(settingsFile, "utf8")) }; } catch (e) { overlaySettings = { ...DEFAULTS }; }
}
function saveSettings() { try { fs.writeFileSync(settingsFile, JSON.stringify(overlaySettings, null, 2)); } catch (e) {} }

let win = null;
let overlay = null;
let lastState = { active: false };
let moving = false;
let previewUntil = 0;
let customSound = "";

/* ---------- Main window ---------- */
function createMain() {
  win = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 420,
    minHeight: 640,
    title: "Repline",
    backgroundColor: "#0c0f16",
    // 1.48.2: the hidden title bar of 1.48.0 (titleBarStyle "hidden" + titleBarOverlay) kept the window from opening on
    // Windows. Back to the normal Windows bar, dark (nativeTheme) and titled just "Repline".
    icon: path.join(__dirname, "app", "icons", "icon-window-256.png"),
    autoHideMenuBar: true,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false,
      backgroundThrottling: false, // keep the timer and the overlay running while the game is in front
      autoplayPolicy: "no-user-gesture-required"
    }
  });
  // 1.48.1: show the window once it has painted, and in any case after 5 s (a window that never shows looked like
  // "Repline runs but does not open"). Every step goes to updates.log.
  let shown = false;
  const reveal = (why) => {
    if (shown || !win) return; shown = true; ulog("window", why, app.getVersion());
    if (!startedByWindows) { win.show(); return; }
    win.minimize(); // started by Windows: wait in the taskbar
    if (!win.isVisible()) { win.showInactive(); win.minimize(); }
  };
  win.once("ready-to-show", () => reveal("ready"));
  setTimeout(() => reveal("timeout"), 5000);
  win.webContents.on("render-process-gone", (_e, d) => { ulog("renderer gone", d && d.reason); reveal("renderer gone"); try { win.reload(); } catch (e) {} });
  win.webContents.on("did-fail-load", (_e, code, desc) => { ulog("load failed", code, desc); reveal("load failed"); });
  win.on("page-title-updated", (e) => e.preventDefault()); // the bar says "Repline", not the page title
  win.loadFile(path.join(__dirname, "app", "index.html"));
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https?:/.test(url)) shell.openExternal(url); return { action: "deny" }; });
  win.webContents.on("will-navigate", (e, url) => { if (/^https?:/.test(url)) { e.preventDefault(); shell.openExternal(url); } else if (!/^file:/.test(url)) e.preventDefault(); }); // never javascript:, data: or other schemes
  // 1.45.0: tell the page when nobody can see it (minimized, hidden, or in the background), so decoration can rest.
  // backgroundThrottling is off for the timer, which also keeps the page's own "hidden" state from changing.
  const sendWin = () => { if (win) win.webContents.send("win:state", { min: win.isMinimized() || !win.isVisible(), focus: win.isFocused(), full: win.isFullScreen() }); };
  ["minimize", "restore", "hide", "show", "blur", "focus", "enter-full-screen", "leave-full-screen"].forEach((ev) => win.on(ev, sendWin));
  win.webContents.on("before-input-event", (e, i) => { if (i.type === "keyDown" && i.key === "F11" && !i.control && !i.alt && !i.shift) { e.preventDefault(); win.setFullScreen(!win.isFullScreen()); } });
  win.on("closed", () => { win = null; app.quit(); });
}

/* ---------- Overlay window ---------- */
let musicRow = false; // 1.45.0: the overlay grows by one line while it shows the song
function overlaySize() { const k = SIZES[overlaySettings.size] || 1; return { w: Math.round(BASE.w * k), h: Math.round((BASE.h + (musicRow ? 30 : 0)) * k), k }; }
function presetPoint(pos, w, h) {
  const a = screen.getPrimaryDisplay().workArea;
  const col = pos[1] === "l" ? 0 : pos[1] === "c" ? 1 : 2;
  const row = pos[0] === "t" ? 0 : pos[0] === "m" ? 1 : 2;
  const x = col === 0 ? a.x + MARGIN : col === 1 ? a.x + Math.round((a.width - w) / 2) : a.x + a.width - w - MARGIN;
  const y = row === 0 ? a.y + MARGIN : row === 1 ? a.y + Math.round((a.height - h) / 2) : a.y + a.height - h - MARGIN;
  return { x, y };
}
function onScreen(x, y, w, h) {
  return screen.getAllDisplays().some((d) => { const b = d.workArea; return x + w > b.x + 20 && x < b.x + b.width - 20 && y + h > b.y + 20 && y < b.y + b.height - 20; });
}
function overlayBounds() {
  const { w, h } = overlaySize();
  let p;
  if (overlaySettings.position === "custom" && overlaySettings.x != null && onScreen(overlaySettings.x, overlaySettings.y, w, h)) p = { x: overlaySettings.x, y: overlaySettings.y };
  else p = presetPoint(overlaySettings.position === "custom" ? "tl" : overlaySettings.position, w, h);
  return { x: p.x, y: p.y, width: w, height: h };
}
function createOverlay() {
  if (overlay) return;
  overlay = new BrowserWindow({
    ...overlayBounds(),
    frame: false,
    transparent: true,
    backgroundColor: "#00000000",
    resizable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    focusable: false,
    hasShadow: false,
    alwaysOnTop: true,
    show: false,
    title: "Repline overlay",
    webPreferences: { preload: path.join(__dirname, "overlay-preload.js"), contextIsolation: true, nodeIntegration: false, sandbox: true, backgroundThrottling: false, autoplayPolicy: "no-user-gesture-required" }
  });
  overlay.setAlwaysOnTop(true, "screen-saver");
  overlay.setVisibleOnAllWorkspaces(true);
  overlay.setIgnoreMouseEvents(true);
  overlay.loadFile(path.join(__dirname, "overlay.html"));
  overlay.webContents.on("did-finish-load", () => { applyOverlayLook(); sendOverlay(); updateOverlayVisibility(); if (customSound) overlay.webContents.send("overlay:custom", customSound); });
  overlay.on("moved", () => {
    if (!moving) return;
    const [x, y] = overlay.getPosition();
    overlaySettings = { ...overlaySettings, position: "custom", x, y };
    saveSettings();
    if (win) win.webContents.send("overlay:settings", overlaySettings);
  });
  overlay.on("closed", () => { overlay = null; });
}
function applyOverlayLook() {
  if (!overlay) return;
  const { k } = overlaySize();
  overlay.setBounds(overlayBounds());
  overlay.webContents.setZoomFactor(k);
  overlay.webContents.send("overlay:look", { opacity: overlaySettings.opacity, hotkeys: overlaySettings.hotkeys, look: overlaySettings.look === "obsidian" ? "obsidian" : "smoked" });
}
function sendOverlay() { if (overlay) overlay.webContents.send("overlay:state", { ...lastState, moving }); }
/* Breathing guide in the overlay (Ctrl+Shift+B): box breathing, 4 rounds, works between games without a routine running */
let breathUntil = 0, breathT = null;
/* Ctrl+Shift+H "Between games" (1.41.0): 60 s, three long breaths out, fist pumps, then the player's word and if-then plan
   from the Mental warm-up (sent by the web app with head:set). Same window and same switch-off as the breathing guide. */
let headPick = { word: "", plan: "" }, breathKind = "";
ipcMain.on("head:set", (_e, v) => { headPick = { word: String((v && v.word) || "").slice(0, 24), plan: String((v && v.plan) || "").slice(0, 90) }; });
function toggleBreath(kind) {
  if (!overlay) createOverlay();
  kind = kind === "between" ? "between" : "box";
  const on = Date.now() >= breathUntil || breathKind !== kind;
  const secs = kind === "between" ? 60 : 64;
  breathUntil = on ? Date.now() + secs * 1000 : 0; breathKind = on ? kind : "";
  clearTimeout(breathT);
  if (on) breathT = setTimeout(() => { breathUntil = 0; breathKind = ""; if (overlay) overlay.webContents.send("overlay:breath", { on: false }); updateOverlayVisibility(); }, secs * 1000 + 500);
  overlay.webContents.send("overlay:breath", { on, at: Date.now(), seconds: secs, kind, word: headPick.word, plan: headPick.plan });
  updateOverlayVisibility();
}
/* Focus Tunnel + Look Around edge light: a full-screen, click-through window over the game. It only draws, it reads nothing. */
let tunnel = null, tunnelCfg = { on: false }, edgeUntil = 0, edgeT = null;
function tunnelJS(code) {
  if (!tunnel) return;
  const run = () => tunnel && tunnel.webContents.executeJavaScript(code).catch(() => {});
  if (tunnel.webContents.isLoading()) tunnel.webContents.once("did-finish-load", run); else run();
}
function createTunnel() {
  if (tunnel) return;
  const b = screen.getPrimaryDisplay().bounds;
  tunnel = new BrowserWindow({
    x: b.x, y: b.y, width: b.width, height: b.height, frame: false, transparent: true, backgroundColor: "#00000000",
    resizable: false, movable: false, minimizable: false, maximizable: false, fullscreenable: false, skipTaskbar: true,
    focusable: false, hasShadow: false, alwaysOnTop: true, show: false, title: "Repline focus tunnel", enableLargerThanScreen: true, thickFrame: false,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, backgroundThrottling: false }
  });
  tunnel.setAlwaysOnTop(true, "screen-saver");
  tunnel.setVisibleOnAllWorkspaces(true);
  tunnel.setIgnoreMouseEvents(true);
  tunnel.loadFile(path.join(__dirname, "tunnel.html"));
  tunnel.on("closed", () => { tunnel = null; });
}
/* Pump Mode: the tunnel only shows while the pump slot is out. Repline listens for the pump key and the "off" keys
   the way push-to-talk does (uiohook, never blocks a key, nothing is stored or sent). The hook only runs while Pump Mode is on. */
let hook = null, pumpCfg = { on: false, pump: "", edit: "", keep: [], hold: 8 }, pumpActive = false, pumpT = null, capture = null;
let KEYNAME = null;
function keyName(id) {
  if (id.startsWith("m")) return "Mouse " + id.slice(1);
  if (!KEYNAME) { try { const { UiohookKey } = require("uiohook-napi"); KEYNAME = {}; for (const [n, c] of Object.entries(UiohookKey)) if (KEYNAME[c] == null) KEYNAME[c] = n; } catch (e) { KEYNAME = {}; } }
  return KEYNAME[+id.slice(1)] || "Key " + id.slice(1);
}
function hookStart() {
  if (hook) return true;
  try {
    const { uIOhook } = require("uiohook-napi");
    uIOhook.on("keydown", (e) => onInput("k" + e.keycode));
    uIOhook.on("mousedown", (e) => { if (+e.button >= 3) onInput("m" + e.button); });
    uIOhook.start(); hook = uIOhook; return true;
  } catch (e) { ulog("key hook failed", e); hook = null; return false; }
}
function hookStop() { if (!hook) return; try { hook.removeAllListeners(); hook.stop(); } catch (e) {} hook = null; }
const needHook = () => !!capture || xhCfg.on || (pumpCfg.on && !!pumpCfg.pump && !!pumpCfg.edit && tunnelCfg.pump && tunnelCfg.on);
function hookSync() { if (needHook()) hookStart(); else hookStop(); }
function onInput(id) {
  if (capture) { const cb = capture; capture = null; cb(id); hookSync(); return; }
  xhKey(id);
  if (!pumpCfg.on) return;
  // pump key: tunnel on. Edit key and movement keys: keep it. Every other key or side mouse button: pump is away.
  if (id === pumpCfg.pump) setPump(true);
  else if (id === pumpCfg.edit || pumpCfg.keep.includes(id)) return;
  else if (pumpActive) setPump(false);
}
function setPump(on) {
  clearTimeout(pumpT);
  pumpActive = on;
  if (on) createTunnel();
  applyTunnel();
}
ipcMain.on("pump:set", (_e, c) => {
  c = c && typeof c === "object" ? c : {};
  const ok = (x) => typeof x === "string" && /^[km]\d{1,6}$/.test(x);
  pumpCfg = { on: !!c.on, pump: ok(c.pump) ? c.pump : "", edit: ok(c.edit) ? c.edit : "", keep: Array.isArray(c.keep) ? c.keep.filter(ok).slice(0, 30) : [], hold: Math.max(0, Math.min(30, +c.hold || 0)) };
  if (!pumpCfg.on) { pumpActive = false; clearTimeout(pumpT); }
  hookSync(); applyTunnel();
});
ipcMain.handle("pump:capture", () => new Promise((resolve) => {
  if (capture) { resolve(null); return; }
  const t = setTimeout(() => { if (capture) { capture = null; hookSync(); } resolve(null); }, 10000);
  capture = (id) => { clearTimeout(t); resolve({ id, name: keyName(id) }); };
  if (!hookStart()) { capture = null; clearTimeout(t); resolve({ error: "hook" }); }
}));
// Movement keys that keep the tunnel on (walking, jumping, sprinting, crouching with the pump out)
ipcMain.handle("pump:defaults", () => { try { const { UiohookKey } = require("uiohook-napi"); return ["W", "A", "S", "D", "Space", "Shift", "Ctrl"].map((k) => ({ id: "k" + UiohookKey[k], name: k })); } catch (e) { return []; } });
function applyTunnel() {
  if (!tunnel) return;
  const eff = { ...tunnelCfg, on: tunnelCfg.on && (!tunnelCfg.pump || pumpActive) };
  tunnelJS(`window.apply(${JSON.stringify(eff)})`);
  const show = eff.on || Date.now() < edgeUntil || (tunnelCfg.on && tunnelCfg.pump);
  if (show && !tunnel.isVisible()) {
    // cover the whole screen, taskbar area included (Windows may shrink a new window to the work area)
    tunnel.setBounds(screen.getPrimaryDisplay().bounds);
    tunnel.showInactive();
    tunnel.setBounds(screen.getPrimaryDisplay().bounds);
    if (overlay && overlay.isVisible()) overlay.moveTop();
  }
  if (!show && tunnel.isVisible()) tunnel.hide();
}
ipcMain.on("tunnel:set", (_e, c) => {
  c = c && typeof c === "object" ? c : {};
  const n = (v, lo, hi, d) => { v = +v; return isFinite(v) ? Math.max(lo, Math.min(hi, v)) : d; };
  tunnelCfg = { on: !!c.on, size: n(c.size, 3, 70, 34), dark: n(c.dark, 10, 90, 55), soft: n(c.soft, 0, 100, 60), shape: c.shape === "square" ? "square" : "circle", pump: !!c.pump };
  if (tunnelCfg.on) createTunnel();
  hookSync(); applyTunnel();
});
function edgeFlash(dir) {
  if (!["l", "r", "u", "b"].includes(dir)) return;
  createTunnel();
  edgeUntil = Date.now() + 1800;
  applyTunnel();
  tunnelJS(`window.flash(${JSON.stringify(dir)})`);
  clearTimeout(edgeT); edgeT = setTimeout(() => { edgeUntil = 0; applyTunnel(); }, 1900);
}
/* In-game Coach (was Focus Cue): the page decides when to call out; the overlay shows the call and speaks it */
let cueUntil = 0, cueT = null;
ipcMain.on("cue:show", (_e, c) => {
  if (!c || typeof c !== "object") return;
  if (c.kind === "look" && c.edge) edgeFlash(String(c.dir || ""));
  if (!overlay) createOverlay();
  const ms = Math.max(1200, Math.min(6000, +c.ms || 3500)), show = c.show !== false;
  if (show) { cueUntil = Date.now() + ms; clearTimeout(cueT); cueT = setTimeout(() => { cueUntil = 0; updateOverlayVisibility(); }, ms + 200); }
  overlay.webContents.send("overlay:cue", {
    kind: c.kind === "ack" ? "ack" : c.kind === "lock" ? "lock" : c.kind === "look" ? "look" : "cue",
    word: String(c.word || "").slice(0, 24), plan: String(c.plan || "").slice(0, 140), note: String(c.note || "").slice(0, 60),
    ok: !!c.ok, voice: !!c.voice, tone: !!c.tone, say: String(c.say || "").slice(0, 200), clip: /^voice\/(energetic|calm|clear)\/[a-z-]+\.mp3$/.test(String(c.clip || "")) ? String(c.clip) : "", ms, show
  });
  updateOverlayVisibility();
});
function updateOverlayVisibility() {
  if (!overlay) return;
  const show = (overlaySettings.enabled && (lastState.active || moving)) || Date.now() < previewUntil || Date.now() < breathUntil || Date.now() < cueUntil;
  if (show && !overlay.isVisible()) { overlay.showInactive(); overlay.moveTop(); }
  if (!show && overlay.isVisible()) overlay.hide();
}
function setMoving(on) {
  moving = !!on;
  if (!overlay) createOverlay();
  overlay.setIgnoreMouseEvents(!moving);
  overlay.setFocusable(moving);
  sendOverlay();
  updateOverlayVisibility();
  if (moving) overlay.showInactive();
}

/* ---------- Hotkeys that work while the game is in front ----------
   1.45.0: every key can be changed in Settings → Keybinds (saved in keys.json). An empty key means off. */
const KEY_DEFAULTS = {
  toggle: "CommandOrControl+Shift+Space", next: "CommandOrControl+Shift+N", restart: "CommandOrControl+Shift+R", end: "CommandOrControl+Shift+E",
  overlay: "CommandOrControl+Shift+O", breath: "CommandOrControl+Shift+B", head: "CommandOrControl+Shift+H",
  gameMode: "CommandOrControl+Shift+F10", coachPause: "CommandOrControl+Shift+C",
  mPlay: "CommandOrControl+Shift+M", mNext: "CommandOrControl+Shift+.", mPrev: "CommandOrControl+Shift+,", mUp: "CommandOrControl+Shift+Up", mDown: "CommandOrControl+Shift+Down"
};
let keyMap = { ...KEY_DEFAULTS }, keyFile = null, keyFailed = [];
const ACCEL = /^((CommandOrControl|Alt|Shift)\+){1,3}([A-Z0-9]|F([1-9]|1[0-9]|2[0-4])|Up|Down|Left|Right|Space|Tab|Home|End|PageUp|PageDown|Insert|Delete|Backspace|Enter|Plus|[,.\/;'\[\]\\`=-]|num[0-9])$/;
const validAccel = (a) => typeof a === "string" && ACCEL.test(a) && /(CommandOrControl|Alt)\+/.test(a) && new Set(a.split("+").slice(0, -1)).size === a.split("+").length - 1;
function keysLoad() {
  keyFile = path.join(app.getPath("userData"), "keys.json");
  try { const k = JSON.parse(fs.readFileSync(keyFile, "utf8")); for (const n of Object.keys(KEY_DEFAULTS)) if (n in k && (k[n] === "" || validAccel(k[n]))) keyMap[n] = k[n]; } catch (e) {}
}
function registerHotkeys() {
  globalShortcut.unregisterAll();
  keyFailed = [];
  const used = new Set();
  for (const [name, accel] of Object.entries(keyMap)) {
    // Game Mode must always be switchable off from the game, even with the other hotkeys off.
    if (!overlaySettings.hotkeys && !(name === "gameMode" && gmCfg.on)) continue;
    if (!accel || used.has(accel)) continue;
    used.add(accel);
    try {
      const ok = globalShortcut.register(accel, () => {
        if (name === "gameMode") { gmToggle(); return; }
        if (name === "breath") { toggleBreath(); return; }
        if (name === "head") { toggleBreath("between"); return; }
        if (name === "overlay") { overlaySettings.enabled = !overlaySettings.enabled; saveSettings(); updateOverlayVisibility(); if (win) win.webContents.send("overlay:settings", overlaySettings); return; }
        if (name === "end" && win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); }
        if (win) win.webContents.send("hotkey", name);
      });
      if (!ok) keyFailed.push(name);
    } catch (e) { keyFailed.push(name); }
  }
}
ipcMain.handle("keys:get", () => ({ keys: { ...keyMap }, defaults: { ...KEY_DEFAULTS }, failed: keyFailed.slice(), on: !!overlaySettings.hotkeys }));
ipcMain.handle("keys:set", (_e, m) => {
  if (m && typeof m === "object") for (const n of Object.keys(KEY_DEFAULTS)) if (n in m && (m[n] === "" || validAccel(m[n]))) keyMap[n] = m[n];
  try { fs.writeFileSync(keyFile, JSON.stringify(keyMap, null, 2)); } catch (e) {}
  registerHotkeys();
  return { keys: { ...keyMap }, defaults: { ...KEY_DEFAULTS }, failed: keyFailed.slice(), on: !!overlaySettings.hotkeys };
});
// While the player records a new key in Settings, the old global keys must not fire.
ipcMain.on("win:full", () => { if (win) win.setFullScreen(!win.isFullScreen()); });
ipcMain.on("keys:pause", (_e, on) => { if (on) globalShortcut.unregisterAll(); else registerHotkeys(); });

/* ---------- Music (1.45.0) ----------
   The player picks one folder; Repline lists the MP3 files in it (subfolders included) and plays them in the app.
   Only that folder is read, nothing is uploaded. The folder is saved in music.json. */
const { pathToFileURL } = require("url");
let musicFile = null, music = { root: "" };
function musicLoad() { musicFile = path.join(app.getPath("userData"), "music.json"); try { music = { root: "", ...JSON.parse(fs.readFileSync(musicFile, "utf8")) }; } catch (e) {} }
function musicSave() { try { fs.writeFileSync(musicFile, JSON.stringify(music)); } catch (e) {} }
function musicScan() {
  const root = music.root, out = [];
  if (!root) return { root: "", files: [] };
  try { if (!fs.statSync(root).isDirectory()) return { root, files: [], missing: true }; } catch (e) { return { root, files: [], missing: true }; }
  const walk = (dir, depth) => {
    if (depth > 8 || out.length >= 5000) return;
    let ents = [];
    try { ents = fs.readdirSync(dir, { withFileTypes: true }); } catch (e) { return; }
    for (const d of ents) {
      if (out.length >= 5000) return;
      if (d.name.startsWith(".")) continue;
      const full = path.join(dir, d.name);
      if (d.isDirectory()) walk(full, depth + 1);
      else if (d.isFile() && /\.mp3$/i.test(d.name)) {
        try { const st = fs.statSync(full); out.push({ rel: path.relative(root, full).split(path.sep).join("/"), size: st.size, mtime: Math.round(st.mtimeMs), url: pathToFileURL(full).href }); } catch (e) {}
      }
    }
  };
  walk(root, 0);
  return { root, files: out };
}
function musicPath(rel) {
  if (!music.root || typeof rel !== "string") return null;
  const full = path.resolve(music.root, rel);
  const r = path.relative(music.root, full);
  if (!r || r.startsWith("..") || path.isAbsolute(r) || !/\.mp3$/i.test(full)) return null;
  return full;
}
ipcMain.handle("music:get", () => ({ root: music.root, name: music.root ? path.basename(music.root) : "" }));
ipcMain.handle("music:pick", async () => {
  const r = await dialog.showOpenDialog(win, { title: "Choose your music folder", properties: ["openDirectory"] });
  if (r.canceled || !r.filePaths[0]) return null;
  music = { root: r.filePaths[0] }; musicSave();
  return musicScan();
});
ipcMain.handle("music:scan", () => { try { return musicScan(); } catch (e) { ulog("music scan failed", e); return { root: music.root, files: [] }; } });
ipcMain.handle("music:forget", () => { music = { root: "" }; try { fs.unlinkSync(musicFile); } catch (e) {} return true; });
// Start and end of one file, for the title, artist and length (ID3 tags). Read-only, inside the chosen folder only.
ipcMain.handle("music:head", (_e, rel) => {
  const full = musicPath(rel); if (!full) return null;
  let fd = null;
  const part = (pos, n) => { const b = Buffer.alloc(Math.max(0, n)); const got = n > 0 ? fs.readSync(fd, b, 0, n, pos) : 0; return new Uint8Array(b.subarray(0, got)); };
  try {
    fd = fs.openSync(full, "r");
    const size = fs.fstatSync(fd).size, first = part(0, Math.min(10, size));
    const ss = (i) => ((first[i] & 127) << 21) | ((first[i + 1] & 127) << 14) | ((first[i + 2] & 127) << 7) | (first[i + 3] & 127);
    const audioAt = first.length === 10 && first[0] === 73 && first[1] === 68 && first[2] === 51 ? 10 + ss(6) + (first[5] & 16 ? 10 : 0) : 0;
    return { size, audioAt, tag: audioAt ? part(0, Math.min(audioAt, 65536, size)) : first, frame: part(audioAt, Math.min(4096, size - audioAt)), tail: size >= 128 ? part(size - 128, 128) : null };
  } catch (e) { return null; } finally { try { if (fd != null) fs.closeSync(fd); } catch (e) {} }
});

/* ---------- IPC ---------- */
ipcMain.handle("overlay:get", () => ({ ...overlaySettings, displays: screen.getAllDisplays().length }));
ipcMain.handle("overlay:set", (_e, patch) => {
  const allowed = ["enabled", "position", "size", "opacity", "hotkeys", "look"];
  for (const k of allowed) if (patch && k in patch) overlaySettings[k] = patch[k];
  if (patch && patch.position && patch.position !== "custom") { overlaySettings.x = null; overlaySettings.y = null; }
  overlaySettings.opacity = Math.min(1, Math.max(0.4, Number(overlaySettings.opacity) || 0.92));
  overlaySettings.look = overlaySettings.look === "obsidian" ? "obsidian" : "smoked";
  saveSettings();
  if (overlaySettings.enabled) createOverlay();
  applyOverlayLook();
  updateOverlayVisibility();
  registerHotkeys();
  return { ...overlaySettings };
});
ipcMain.handle("overlay:move", (_e, on) => { setMoving(on); return moving; });
ipcMain.handle("overlay:preview", (_e, p) => {
  if (!overlay) createOverlay();
  previewUntil = Date.now() + 2700;
  updateOverlayVisibility();
  const send = () => overlay && overlay.webContents.send("overlay:preview", { sound: String(p && p.sound || "chime"), anim: String(p && p.anim || "wave") });
  if (overlay.webContents.isLoading()) overlay.webContents.once("did-finish-load", send); else send();
  setTimeout(updateOverlayVisibility, 2800);
  return true;
});
ipcMain.on("overlay:custom", (_e, dataUrl) => {
  customSound = typeof dataUrl === "string" && /^data:audio\//.test(dataUrl) && dataUrl.length < 1500000 ? dataUrl : "";
  if (overlay) overlay.webContents.send("overlay:custom", customSound);
});

/* ---------- Discord sign-in for the Windows app ----------
   The page asks Supabase for the Discord sign-in URL; we show it in a small window and catch the
   redirect back to repline.pages.dev/auth/desktop, then hand the one-time code to the page. */
const SUPABASE_AUTH = "https://wjwjvwjwlipjxsgufffj.supabase.co/auth/v1/authorize";
const DESKTOP_RETURN = "https://repline.pages.dev/auth/desktop";
let authWin = null;
ipcMain.handle("auth:discord", (_e, url) => new Promise((resolve) => {
  if (typeof url !== "string" || !url.startsWith(SUPABASE_AUTH)) return resolve(null);
  if (authWin) { authWin.focus(); return resolve(null); }
  let done = false;
  const finish = (code) => { if (done) return; done = true; resolve(code || null); if (authWin) { const w = authWin; authWin = null; w.close(); } };
  authWin = new BrowserWindow({
    width: 520, height: 780, parent: win || undefined, modal: false, title: "Sign in with Discord",
    backgroundColor: "#0c0f16", autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, partition: "persist:repline-auth" }
  });
  const check = (ev, target) => {
    if (typeof target === "string" && target.startsWith(DESKTOP_RETURN)) {
      if (ev && ev.preventDefault) ev.preventDefault();
      let code = null; try { code = new URL(target).searchParams.get("code"); } catch (e) {}
      finish(code);
    }
  };
  authWin.webContents.on("will-redirect", check);
  authWin.webContents.on("will-navigate", check);
  authWin.webContents.setWindowOpenHandler(({ url: u }) => { if (/^https?:/.test(u)) shell.openExternal(u); return { action: "deny" }; });
  authWin.on("closed", () => { authWin = null; finish(null); });
  authWin.loadURL(url);
}));

ipcMain.on("overlay:state", (_e, state) => {
  lastState = state && typeof state === "object" ? state : { active: false };
  const mr = !!(lastState.music && lastState.music.show);
  if (mr !== musicRow) { musicRow = mr; applyOverlayLook(); }
  sendOverlay();
  updateOverlayVisibility();
  updateRpc();
});

/* ---------- Discord status ("Playing Repline") ----------
   Talks to the Discord app on this PC. Shows the running set while a routine is active, nothing otherwise. */
const DISCORD_APP_ID = "1570194691465420870";
let rpc = null, rpcReady = false, rpcConnecting = false, rpcRetry = 0, rpcKey = "", rpcSentAt = 0, rpcTimer = 0;
let rpcSettings = { on: true, name: true };
function rpcConnect() {
  if (rpcReady || rpcConnecting || Date.now() < rpcRetry) return;
  let Client; try { ({ Client } = require("@xhayper/discord-rpc")); } catch (e) { return; }
  rpcConnecting = true;
  rpc = new Client({ clientId: DISCORD_APP_ID, transport: { type: "ipc" } });
  rpc.on("ready", () => { rpcReady = true; rpcConnecting = false; rpcKey = ""; updateRpc(); });
  rpc.on("disconnected", () => { rpcReady = false; rpcRetry = Date.now() + 60000; });
  rpc.login().catch(() => { rpcConnecting = false; rpcReady = false; rpcRetry = Date.now() + 60000; });
}
function rpcActivity(s) {
  if (!rpcSettings.on || !s || !s.active) return null;
  const pos = `Set ${s.idx + 1} of ${s.count}${rpcSettings.name && s.routine ? " · " + s.routine : ""}`;
  const a = { largeImageKey: "https://repline.pages.dev/icons/icon-512.png", largeImageText: "Repline · Daily Pro Routine", buttons: [{ label: "Get Repline", url: "https://repline.pages.dev" }], instance: false };
  if (s.status === "wechsel") return Object.assign(a, { details: `Getting ready · next: ${s.name}`, state: pos, endTimestamp: s.switchEnd ? new Date(s.switchEnd) : undefined });
  if (s.status === "pause") return Object.assign(a, { details: `Paused · ${s.name}`, state: pos });
  if (s.status === "fertig") return Object.assign(a, { details: s.next ? "Set done" : "Routine done", state: pos });
  if (s.status === "laeuft") {
    const now = Date.now(), e = s.elapsed + (now - s.at);
    if (s.kind === "timer" && s.total) return Object.assign(a, { details: s.name, state: pos, endTimestamp: new Date(now + Math.max(0, s.total - e)) });
    return Object.assign(a, { details: s.name, state: pos, startTimestamp: new Date(now - e) });
  }
  return Object.assign(a, { details: s.name, state: `Ready · ${pos}` });
}
function updateRpc() {
  const act = rpcActivity(lastState);
  if (!act && !rpcReady) return;
  if (act) rpcConnect();
  if (!rpcReady) return;
  const key = act ? [act.details, act.state, lastState.status, lastState.idx, lastState.switchEnd || "", Math.round((lastState.elapsed || 0) / 30000)].join("|") : "none";
  if (key === rpcKey) return;
  const wait = 15000 - (Date.now() - rpcSentAt);   // Discord allows about 5 updates per 20 seconds
  clearTimeout(rpcTimer);
  if (wait > 0) { rpcTimer = setTimeout(updateRpc, wait); return; }
  rpcKey = key; rpcSentAt = Date.now();
  const p = act ? rpc.user && rpc.user.setActivity(act) : rpc.user && rpc.user.clearActivity();
  if (p && p.catch) p.catch(() => {});
}
ipcMain.on("rpc:set", (_e, v) => {
  rpcSettings = { on: !(v && v.on === false), name: !(v && v.name === false) }; rpcKey = "";
  if (!rpcSettings.on && rpc) { try { rpc.destroy(); } catch (e) {} rpc = null; rpcReady = false; rpcConnecting = false; return; } // Tweaks: off = no Discord connection at all
  updateRpc();
});

/* ---------- Training reminder as a Windows notification (while Repline is open) ---------- */
let remCfg = null, remFile = null, remSent = { day: "", danger: "" };
function remLoad() { remFile = path.join(app.getPath("userData"), "reminder.json"); try { remSent = Object.assign(remSent, JSON.parse(fs.readFileSync(remFile, "utf8"))); } catch (e) {} }
function remSave() { try { fs.writeFileSync(remFile, JSON.stringify(remSent)); } catch (e) {} }
function notify(title, body) {
  if (!Notification.isSupported()) return;
  const n = new Notification({ title, body, icon: path.join(__dirname, "app", "icons", "icon-window-256.png"), silent: false });
  n.on("click", () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); } });
  n.show();
}
function remTick() {
  const r = remCfg; if (!r || !r.on || r.win === false) return;
  const d = new Date(), p2 = (n) => String(n).padStart(2, "0");
  const day = `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`, dow = ((d.getDay() + 6) % 7) + 1, mins = d.getHours() * 60 + d.getMinutes();
  const [hh, mm] = String(r.time || "18:00").split(":").map(Number), at = hh * 60 + (mm || 0);
  if ((r.days || []).indexOf(dow) >= 0 && mins >= at && mins < at + 180 && remSent.day !== day) {
    remSent.day = day; remSave();
    if (!(r.skip && r.trained)) notify("Time for your routine", `One routine today. Every minute counts on the leaderboard.${r.usual ? " Your usual: " + r.usual + "." : ""}`);
  }
}
ipcMain.on("reminder:set", (_e, v) => { remCfg = v && typeof v === "object" ? v : null; remTick(); });


/* ---------- Game detection (anti-cheat safe) ----------
   Only reads the Windows process list (the same list Task Manager and Discord show), every 10 seconds while a
   routine runs. Never opens the game, its memory, files or network. */
const GAMES = { fortnite: /^"fortniteclient-win64-shipping/m, kovaaks: /^"fpsaimtrainer/m };
let gameOn = false, gameTimer = 0, gameState = { fortnite: false, kovaaks: false, at: 0, ok: process.platform === "win32" };
function pollGames() {
  if (process.platform !== "win32") return;
  execFile("tasklist", ["/FO", "CSV", "/NH"], { windowsHide: true, timeout: 8000, maxBuffer: 8 * 1024 * 1024 }, (err, out) => {
    if (err) { gameState = { ...gameState, at: Date.now(), ok: false }; }
    else {
      const t = String(out).toLowerCase();
      gameState = { fortnite: GAMES.fortnite.test(t), kovaaks: GAMES.kovaaks.test(t), at: Date.now(), ok: true };
    }
    if (win) win.webContents.send("game:state", gameState);
  });
}
ipcMain.handle("game:watch", (_e, on) => {
  gameOn = !!on;
  clearInterval(gameTimer);
  if (gameOn) { pollGames(); gameTimer = setInterval(pollGames, 10000); }
  return gameState;
});
ipcMain.handle("game:get", () => gameState);

/* ---------- Crosshair + Game Mode (1.50.0) ----------
   Crosshair: a small click-through window in the middle of the game's screen (like Crosshair X on borderless /
   windowed fullscreen; nothing is drawn into the game). It only shows while Fortnite is in front. Weapon slot keys
   and the hide key are read like push-to-talk (uiohook, never blocked).
   Game Mode: repline-guard.exe (desktop/guard/guard.c) stops Windows key, Alt+Tab, Alt+Esc and Ctrl+Esc, but only
   while the Fortnite window is in front. The same helper tells us when Fortnite is in front. Ctrl+Alt+Del always works. */
const { spawn } = require("child_process");
const XS = ["cross", "t", "dot", "circle", "circlecross", "chevron"];
const kid = (x) => typeof x === "string" && /^[km]\d{1,6}$/.test(x);
function xhClean(c) {
  if (!c || typeof c !== "object") return null;
  const n = (v, a, b, d) => { v = +v; return Number.isFinite(v) ? Math.max(a, Math.min(b, v)) : d; };
  return { style: XS.includes(c.style) ? c.style : "cross", color: /^#[0-9a-f]{6}$/i.test(c.color) ? c.color : "#00ff66", len: n(c.len, 0, 40, 9), thick: n(c.thick, 1, 10, 2),
    gap: n(c.gap, 0, 30, 4), dot: n(c.dot, 0, 8, 0), ol: !!c.ol, olw: n(c.olw, 1, 4, 1), op: n(c.op, 20, 100, 100), rot: n(c.rot, 0, 45, 0) };
}
let xhCfg = { on: false, start: null, slots: [], hide: "", x: 0, y: 0 }, xhCur = null, xhHidden = false, xhTestUntil = 0, xhTestObj = null, xhTestT = null, xhPollT = null;
let hud = null, hudKey = "", toastUntil = 0, toastT = null;
let guard = null, guardFails = 0, guardBuf = "", fg = { known: false, game: false, rect: null };
let gmCfg = { on: false, clip: false }, gmBlocked = 0, gmError = "";
function guardPath() {
  const p = app.isPackaged ? path.join(process.resourcesPath, "repline-guard.exe") : path.join(__dirname, "guard", "repline-guard.exe");
  return fs.existsSync(p) ? p : null;
}
const guardOk = () => process.platform === "win32" && !!guardPath() && guardFails < 4;
const guardNeeded = () => process.platform === "win32" && (xhCfg.on || gmCfg.on);
function guardSend(s) { try { if (guard && guard.stdin.writable) guard.stdin.write(s + "\n"); } catch (e) {} }
function guardSync() {
  if (!guardNeeded()) { if (guard) { guardSend("quit"); try { guard.stdin.end(); } catch (e) {} } return; }
  if (!guard && guardOk()) guardStart();
  guardSend("block " + (gmCfg.on ? 1 : 0));
  guardSend("clip " + (gmCfg.on && gmCfg.clip ? 1 : 0));
}
function guardStart() {
  try {
    const g = spawn(guardPath(), [], { windowsHide: true, stdio: ["pipe", "pipe", "ignore"] });
    guard = g; guardBuf = "";
    g.stdout.setEncoding("utf8");
    g.stdout.on("data", (d) => { guardBuf += d; let i; while ((i = guardBuf.indexOf("\n")) >= 0) { const l = guardBuf.slice(0, i).trim(); guardBuf = guardBuf.slice(i + 1); guardLine(l); } });
    g.on("error", (e) => { ulog("guard error", e); guardFails = 9; });
    g.on("exit", (code) => {
      if (guard !== g) return;
      guard = null; fg = { known: false, game: false, rect: null };
      if (guardNeeded()) { guardFails++; ulog("guard stopped", code); setTimeout(guardSync, 2000); }
      xhApply(); gmSend();
    });
  } catch (e) { ulog("guard failed", e); guardFails = 9; guard = null; }
}
function guardLine(l) {
  const p = l.split(" ");
  if (p[0] === "ready") { guardFails = 0; gmError = ""; gmSend(); }
  else if (p[0] === "fg") { fg = p[1] === "1" ? { known: true, game: true, rect: { x: +p[2], y: +p[3], width: +p[4] - +p[2], height: +p[5] - +p[3] } } : { known: true, game: false, rect: fg.rect }; xhApply(); }
  else if (p[0] === "blocked") {
    gmBlocked++;
    toast(p[1] === "win" ? "Game Mode · Windows key stopped · tap twice to use it" : p[1] === "alttab" ? "Game Mode · Alt+Tab stopped" : "Game Mode · key stopped", 0);
  } else if (p[0] === "error") { gmError = "hook"; gmSend(); }
}
function gmState() {
  return { on: gmCfg.on, clip: gmCfg.clip, ok: guardOk(), running: !!guard, blocked: gmBlocked, error: gmError, inGame: fg.known && fg.game, key: keyMap.gameMode || "" };
}
function gmSend() { if (win) win.webContents.send("gamemode:state", gmState()); }
function gmToggle() {
  gmCfg.on = !gmCfg.on;
  guardSync(); registerHotkeys();
  toast(gmCfg.on ? "Game Mode on" : "Game Mode off", gmCfg.on ? 1 : -1);
  gmSend();
}
ipcMain.handle("gamemode:set", (_e, c) => {
  c = c && typeof c === "object" ? c : {};
  const was = gmCfg.on;
  gmCfg = { on: !!c.on, clip: !!c.clip };
  guardSync();
  if (was !== gmCfg.on) { registerHotkeys(); if (c.toast) toast(gmCfg.on ? "Game Mode on" : "Game Mode off", gmCfg.on ? 1 : -1); }
  return gmState();
});
ipcMain.handle("gamemode:get", () => gmState());

// The HUD window: crosshair in the middle, short Game Mode messages under it.
function gameDisplay() {
  try { if (fg.rect && screen.screenToDipRect) return screen.getDisplayMatching(screen.screenToDipRect(null, fg.rect)); } catch (e) {}
  return screen.getPrimaryDisplay();
}
const HUD_W = 520, HUD_H = 340;
function hudBounds() {
  const d = gameDisplay(), b = d.bounds;
  return { x: Math.round(b.x + b.width / 2 - HUD_W / 2), y: Math.round(b.y + b.height / 2 - HUD_H / 2), width: HUD_W, height: HUD_H, scale: Math.max(1, Math.round(d.size.height * d.scaleFactor / 1080)) };
}
function createHud() {
  if (hud) return;
  const b = hudBounds();
  hud = new BrowserWindow({
    x: b.x, y: b.y, width: HUD_W, height: HUD_H, frame: false, transparent: true, backgroundColor: "#00000000", resizable: false, movable: false,
    minimizable: false, maximizable: false, fullscreenable: false, skipTaskbar: true, focusable: false, hasShadow: false, alwaysOnTop: true, show: false,
    title: "Repline crosshair", thickFrame: false,
    webPreferences: { preload: path.join(__dirname, "hud-preload.js"), contextIsolation: true, nodeIntegration: false, sandbox: true, backgroundThrottling: false, autoplayPolicy: "no-user-gesture-required" }
  });
  hud.setAlwaysOnTop(true, "screen-saver");
  hud.setVisibleOnAllWorkspaces(true);
  hud.setIgnoreMouseEvents(true);
  hud.loadFile(path.join(__dirname, "crosshair.html"));
  hud.webContents.on("did-finish-load", () => { hudKey = ""; xhApply(); });
  hud.on("closed", () => { hud = null; hudKey = ""; });
}
function xhGameUp() { return fg.known ? fg.game : guard ? false : !!gameState.fortnite; }
function xhPoll(on) {
  if (on && !xhPollT) { pollGames(); xhPollT = setInterval(pollGames, 5000); }
  if (!on && xhPollT) { clearInterval(xhPollT); xhPollT = null; }
}
function xhApply() {
  const test = Date.now() < xhTestUntil;
  // Without the helper (antivirus, old PC): show while Fortnite runs, checked every 5 s.
  xhPoll(xhCfg.on && !guard && !test && process.platform === "win32");
  const show = !!(test || (xhCfg.on && !xhHidden && xhCur && xhGameUp()));
  const toastOn = Date.now() < toastUntil;
  if (!show && !toastOn) { if (hud && hud.isVisible()) hud.hide(); return; }
  if (!hud) { createHud(); return; }
  const b = hudBounds(), xh = show ? (test ? xhTestObj : xhCur) : null;
  const key = JSON.stringify([b, xh, xhCfg.x, xhCfg.y]);
  if (key !== hudKey) {
    hudKey = key;
    const cb = hud.getBounds();
    if (cb.x !== b.x || cb.y !== b.y) hud.setBounds({ x: b.x, y: b.y, width: HUD_W, height: HUD_H });
    hud.webContents.send("hud:xh", { xh, x: xhCfg.x, y: xhCfg.y, scale: b.scale });
  }
  if (!hud.isVisible()) { hud.showInactive(); hud.setAlwaysOnTop(true, "screen-saver"); }
}
function toast(text, tone) {
  toastUntil = Date.now() + 1800;
  clearTimeout(toastT); toastT = setTimeout(() => { toastUntil = 0; xhApply(); }, 1900);
  xhApply();
  const go = () => hud && hud.webContents.send("hud:toast", { text, tone });
  if (hud && !hud.webContents.isLoading()) go(); else if (hud) hud.webContents.once("did-finish-load", go);
}
function xhKey(id) {
  if (!xhCfg.on) return;
  if (id === xhCfg.hide) { xhHidden = !xhHidden; xhApply(); return; }
  const s = xhCfg.slots.find((x) => x.key === id);
  if (s) { xhCur = s.xh; xhHidden = false; xhApply(); }
}
ipcMain.on("crosshair:set", (_e, c) => {
  c = c && typeof c === "object" ? c : {};
  const n = (v) => Math.max(-80, Math.min(80, Math.round(+v || 0)));
  xhCfg = { on: !!c.on, start: xhClean(c.start), slots: (Array.isArray(c.slots) ? c.slots : []).filter((s) => s && kid(s.key)).slice(0, 8).map((s) => ({ key: s.key, xh: xhClean(s.xh) })),
    hide: kid(c.hide) ? c.hide : "", x: n(c.x), y: n(c.y) };
  xhCur = xhCfg.start; xhHidden = false;
  hookSync(); guardSync(); xhApply();
});
ipcMain.on("crosshair:test", (_e, c) => {
  xhTestObj = xhClean(c);
  xhTestUntil = xhTestObj ? Date.now() + 6000 : 0;
  clearTimeout(xhTestT); xhTestT = setTimeout(() => { xhTestUntil = 0; xhApply(); }, 6100);
  xhApply();
});

/* ---------- KovaaK's results ----------
   KovaaK's saves one small CSV per played scenario in its "stats" folder. We only read those files (never the game),
   and only when the player has KovaaK's tracking on in Repline. Parsed results are cached in kovaaks.json. */
let kvFile = null, kv = { folder: "", files: {} };
function kvLoad() { kvFile = path.join(app.getPath("userData"), "kovaaks.json"); try { kv = Object.assign({ folder: "", files: {} }, JSON.parse(fs.readFileSync(kvFile, "utf8"))); } catch (e) {} }
function kvSave() { try { fs.writeFileSync(kvFile, JSON.stringify(kv)); } catch (e) {} }
function steamLibraries() {
  const roots = new Set();
  const pf86 = process.env["ProgramFiles(x86)"] || "C:\\Program Files (x86)", pf = process.env.ProgramFiles || "C:\\Program Files";
  [path.join(pf86, "Steam"), path.join(pf, "Steam")].forEach((r) => roots.add(r));
  for (const r of Array.from(roots)) {
    try {
      const vdf = fs.readFileSync(path.join(r, "steamapps", "libraryfolders.vdf"), "utf8");
      for (const m of vdf.matchAll(/"path"\s+"([^"]+)"/g)) roots.add(m[1].replace(/\\\\/g, "\\"));
    } catch (e) {}
  }
  for (const d of "CDEFGH") { roots.add(`${d}:\\SteamLibrary`); roots.add(`${d}:\\Steam`); }
  return Array.from(roots);
}
function kvFind() {
  if (kv.folder && fs.existsSync(kv.folder)) return kv.folder;
  for (const r of steamLibraries()) {
    const p = path.join(r, "steamapps", "common", "FPSAimTrainer", "FPSAimTrainer", "stats");
    try { if (fs.statSync(p).isDirectory()) return p; } catch (e) {}
  }
  return "";
}
const KV_DATE = /(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2})\s*Stats\.csv$/i;
// One file → { s: scenario, t: ISO time, sc: score, acc: accuracy %, sens: "30 cm/360" } or null
function kvParse(name, text) {
  const m = KV_DATE.exec(name); if (!m) return null;
  let s = name.slice(0, m.index).replace(/\s*-\s*$/, "").replace(/\s+-\s+(Challenge|Challenge Start|Free Play|Freeplay|Practice)$/i, "").trim();
  const t = new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]);
  if (isNaN(t)) return null;
  const lines = String(text).split(/\r?\n/), kvv = {};
  let shots = 0, hits = 0, inW = false;
  for (const ln of lines) {
    const c = ln.split(",");
    if (/^Weapon,Shots,Hits/i.test(ln)) { inW = true; continue; }
    if (inW) { if (!ln.trim() || /:$/.test(c[0])) inW = false; else { shots += +c[1] || 0; hits += +c[2] || 0; continue; } }
    if (c.length >= 2 && /:$/.test(c[0])) kvv[c[0].slice(0, -1).trim().toLowerCase()] = c.slice(1).join(",").trim();
  }
  const sc = parseFloat(kvv.score);
  if (!isFinite(sc)) return null;
  if (kvv.scenario) s = kvv.scenario;
  if (!s) return null;
  const hs = parseFloat(kvv["horiz sens"]);
  const sens = isFinite(hs) ? `${+hs.toFixed(3)}${kvv["sens scale"] ? " " + kvv["sens scale"] : ""}`.slice(0, 40) : "";
  return { s: s.slice(0, 120), t: t.toISOString(), sc: Math.round(sc * 100) / 100, acc: shots > 0 ? Math.round(hits / shots * 1000) / 10 : null, sens };
}
function kvScan() {
  const folder = kvFind();
  if (!folder) return { found: false, folder: "", rows: [] };
  let names = [];
  try { names = fs.readdirSync(folder).filter((n) => /\.csv$/i.test(n)); } catch (e) { return { found: false, folder, rows: [] }; }
  if (kv.folder !== folder) { kv = { folder, files: {} }; }
  let changed = false;
  for (const n of names.slice(-30000)) {
    if (n in kv.files) continue;
    let rec = null;
    try { const st = fs.statSync(path.join(folder, n)); if (st.size < 2000000) rec = kvParse(n, fs.readFileSync(path.join(folder, n), "utf8")); } catch (e) {}
    kv.files[n] = rec; changed = true;
  }
  if (changed) kvSave();
  const rows = Object.values(kv.files).filter(Boolean).sort((a, b) => (a.t < b.t ? -1 : 1));
  return { found: true, folder, rows };
}
ipcMain.handle("kovaaks:scan", () => { try { return kvScan(); } catch (e) { ulog("kovaaks scan failed", e); return { found: false, folder: "", rows: [] }; } });
ipcMain.handle("kovaaks:pick", async () => {
  const r = await dialog.showOpenDialog(win, { title: "Choose KovaaK's stats folder", properties: ["openDirectory"], message: "Pick the folder FPSAimTrainer\\stats inside your KovaaK's install." });
  if (r.canceled || !r.filePaths[0]) return null;
  let p = r.filePaths[0];
  const inner = path.join(p, "FPSAimTrainer", "stats"), inner2 = path.join(p, "stats");
  if (fs.existsSync(inner)) p = inner; else if (fs.existsSync(inner2)) p = inner2;
  kv = { folder: p, files: {} }; kvSave();
  return kvScan();
});
ipcMain.handle("kovaaks:forget", () => { kv = { folder: "", files: {} }; try { fs.unlinkSync(kvFile); } catch (e) {} return true; });

/* ---------- App ---------- */
/* ---------- Start with Windows (1.30.0) ----------
   On by default for every installed app, once; the player can turn it off in Settings → App and that choice stays.
   Started by Windows the app opens minimized in the taskbar, so it never jumps in front of anything. */
const startedByWindows = process.argv.includes("--autostart");
const autoFile = () => path.join(app.getPath("userData"), "autostart.json");
function autoGet() { try { return !!app.getLoginItemSettings({ args: ["--autostart"] }).openAtLogin; } catch (e) { return false; } }
function autoSet(on) {
  if (!app.isPackaged) return false;
  try { app.setLoginItemSettings({ openAtLogin: !!on, args: ["--autostart"] }); } catch (e) { ulog("autostart failed", e); }
  try { fs.writeFileSync(autoFile(), JSON.stringify({ chosen: true, on: !!on })); } catch (e) {}
  return autoGet();
}
function autoInit() {
  if (!app.isPackaged) return;
  let st = null; try { st = JSON.parse(fs.readFileSync(autoFile(), "utf8")); } catch (e) {}
  if (!st) autoSet(true);
}
ipcMain.handle("autostart:get", () => ({ on: autoGet(), available: app.isPackaged }));
ipcMain.handle("autostart:set", (_e, on) => autoSet(!!on));

// Install counter for the dev Insights page (042_insights.sql): a random install id in %APPDATA%/Repline/install.json,
// one ping per app start with the version. No name, no account, no PC data.
function installPing() {
  if (!app.isPackaged) return;
  const f = path.join(app.getPath("userData"), "install.json");
  let id = null;
  try { id = JSON.parse(fs.readFileSync(f, "utf8")).id; } catch (e) {}
  if (!/^[a-z0-9-]{8,40}$/.test(id || "")) { id = require("crypto").randomUUID(); try { fs.writeFileSync(f, JSON.stringify({ id })); } catch (e) {} }
  const key = "sb_publishable_xA1CO4em6oz2mocDqBC5jg_4WhlX13q";
  fetch("https://wjwjvwjwlipjxsgufffj.supabase.co/rest/v1/rpc/app_ping", { method: "POST", headers: { apikey: key, "Content-Type": "application/json" }, body: JSON.stringify({ p_id: id, p_ver: app.getVersion() }) }).catch(() => {});
}

// 1.48.1: a second start always brings the window up (also when it was hidden), or makes a new one.
app.on("second-instance", () => {
  ulog("second start");
  if (!win || win.isDestroyed()) { if (app.isReady() && !quitting) createMain(); return; }
  if (win.isMinimized()) win.restore();
  win.show(); win.focus();
});
// 1.48.1: never stay running without a window after quitting (a hanging process blocked every new start).
let quitting = false;
app.on("before-quit", () => { quitting = true; setTimeout(() => { ulog("quit took too long, exiting"); app.exit(0); }, 6000).unref(); });
app.whenReady().then(() => {
  ulog("start", app.getVersion(), startedByWindows ? "autostart" : "");
  try { nativeTheme.themeSource = "dark"; } catch (e) {} // dark Windows title bar
  Menu.setApplicationMenu(null);
  loadSettings();
  keysLoad(); musicLoad();
  app.setAppUserModelId("gg.repline.app");
  remLoad(); setInterval(remTick, 30000);
  kvLoad();
  try { setupUpdates(); } catch (e) { ulog("update setup failed", e); }
  try { autoInit(); } catch (e) { ulog("autostart init failed", e); }
  try { installPing(); } catch (e) {}
  createMain();
  try { if (overlaySettings.enabled) createOverlay(); } catch (e) { ulog("overlay failed", e); }
  try { registerHotkeys(); } catch (e) {}
  screen.on("display-metrics-changed", () => { applyOverlayLook(); hudKey = ""; xhApply(); });
});
app.on("will-quit", () => { hookStop(); try { if (guard) { guardSend("quit"); guard.stdin.end(); } } catch (e) {} clearInterval(gameTimer); globalShortcut.unregisterAll(); try { if (rpc && rpcReady) rpc.destroy(); } catch (e) {} });
app.on("window-all-closed", () => app.quit());
