// Feeds the crosshair and short Game Mode messages into the HUD window.
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("hudBridge", {
  onXh: (cb) => ipcRenderer.on("hud:xh", (_e, d) => cb(d)),
  onToast: (cb) => ipcRenderer.on("hud:toast", (_e, d) => cb(d))
});
