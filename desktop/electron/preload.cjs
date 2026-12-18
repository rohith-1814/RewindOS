const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("rewind", {
  call: (op, data = {}) => ipcRenderer.invoke("request", op, data),
  listen: (fn) => ipcRenderer.on("action", (_, action) => fn(action)),
});
