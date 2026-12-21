// Gives the Repline page a small, safe bridge to the Windows app: overlay settings, overlay state, hotkeys,
// game detection (process list only) and KovaaK's results (KovaaK's own stats files).
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("replineDesktop", {
  overlay: {
    get: () => ipcRenderer.invoke("overlay:get"),
    set: (patch) => ipcRenderer.invoke("overlay:set", patch),
    move: (on) => ipcRenderer.invoke("overlay:move", !!on),
    preview: (p) => ipcRenderer.invoke("overlay:preview", p),
    custom: (dataUrl) => ipcRenderer.send("overlay:custom", typeof dataUrl === "string" ? dataUrl : ""),
    push: (state) => ipcRenderer.send("overlay:state", state),
    onSettings: (cb) => ipcRenderer.on("overlay:settings", (_e, s) => cb(s))
  },
  onHotkey: (cb) => ipcRenderer.on("hotkey", (_e, name) => cb(name)),
  onWindow: (cb) => ipcRenderer.on("win:state", (_e, s) => cb(s)),
  titleBar: false, // 1.48.2: Windows draws the (dark) title bar again
  fullScreen: () => ipcRenderer.send("win:full"),
  keys: {
    get: () => ipcRenderer.invoke("keys:get"),
    set: (m) => ipcRenderer.invoke("keys:set", JSON.parse(JSON.stringify(m || {}))),
    pause: (on) => ipcRenderer.send("keys:pause", !!on)
  },
  music: {
    get: () => ipcRenderer.invoke("music:get"),
    pick: () => ipcRenderer.invoke("music:pick"),
    scan: () => ipcRenderer.invoke("music:scan"),
    forget: () => ipcRenderer.invoke("music:forget"),
    head: (rel) => ipcRenderer.invoke("music:head", String(rel || ""))
  },
  cue: (c) => ipcRenderer.send("cue:show", JSON.parse(JSON.stringify(c || {}))),
  head: (v) => ipcRenderer.send("head:set", { word: String((v && v.word) || ""), plan: String((v && v.plan) || "") }),
  tunnel: (c) => ipcRenderer.send("tunnel:set", JSON.parse(JSON.stringify(c || {}))),
  pump: {
    set: (c) => ipcRenderer.send("pump:set", JSON.parse(JSON.stringify(c || {}))),
    capture: () => ipcRenderer.invoke("pump:capture"),
    defaults: () => ipcRenderer.invoke("pump:defaults")
  },
  auth: (url) => ipcRenderer.invoke("auth:discord", url),
  rpc: { set: (v) => ipcRenderer.send("rpc:set", { on: !!(v && v.on), name: !!(v && v.name) }) },
  reminder: { set: (v) => ipcRenderer.send("reminder:set", JSON.parse(JSON.stringify(v || {}))) },
  crosshair: {
    set: (c) => ipcRenderer.send("crosshair:set", JSON.parse(JSON.stringify(c || {}))),
    test: (c) => ipcRenderer.send("crosshair:test", JSON.parse(JSON.stringify(c || null))),
    capture: () => ipcRenderer.invoke("pump:capture")
  },
  gamemode: {
    set: (c) => ipcRenderer.invoke("gamemode:set", JSON.parse(JSON.stringify(c || {}))),
    get: () => ipcRenderer.invoke("gamemode:get"),
    onState: (cb) => ipcRenderer.on("gamemode:state", (_e, s) => cb(s))
  },
  game: {
    watch: (on) => ipcRenderer.invoke("game:watch", !!on),
    get: () => ipcRenderer.invoke("game:get"),
    onState: (cb) => ipcRenderer.on("game:state", (_e, s) => cb(s))
  },
  kovaaks: {
    scan: () => ipcRenderer.invoke("kovaaks:scan"),
    pick: () => ipcRenderer.invoke("kovaaks:pick"),
    forget: () => ipcRenderer.invoke("kovaaks:forget")
  },
  autostart: {
    get: () => ipcRenderer.invoke("autostart:get"),
    set: (on) => ipcRenderer.invoke("autostart:set", !!on)
  },
  updates: {
    get: () => ipcRenderer.invoke("update:get"),
    check: () => ipcRenderer.invoke("update:check"),
    install: () => ipcRenderer.invoke("update:install"),
    onState: (cb) => ipcRenderer.on("update:state", (_e, s) => cb(s))
  }
});
