const {
  app,
  BrowserWindow,
  Tray,
  Menu,
  globalShortcut,
  ipcMain,
  dialog,
  Notification,
  nativeImage,
} = require("electron");
const { spawn } = require("node:child_process"),
  path = require("node:path"),
  fs = require("node:fs"),
  readline = require("node:readline");
let win,
  tray,
  child,
  timer,
  closing = false,
  pending = [],
  conflicts = [],
  current = "",
  lastError = "",
  busy = false;
function call(op, data = {}) {
  return new Promise((resolve, reject) => {
    if (!child?.stdin.writable)
      return reject(Error("Engine disconnected. Restart RewindOS."));
    pending.push({ resolve, reject });
    child.stdin.write(JSON.stringify({ op, data }) + "\n");
  });
}
function action(a) {
  win.show();
  win.focus();
  win.webContents.send("action", a);
}
async function save(auto = false) {
  if (busy) return;
  busy = true;
  try {
    await call("save", { auto });
    lastError = "";
    win.webContents.send("action", "refresh");
    if (!auto && (await call("state")).cfg.notify)
      new Notification({ title: "RewindOS", body: "Workspace saved" }).show();
  } catch (e) {
    lastError = e.message;
    win.webContents.send("action", "refresh");
    if (!auto) throw e;
  } finally {
    busy = false;
  }
}
async function configure() {
  const { cfg } = await call("state");
  clearInterval(timer);
  if (cfg.auto && !cfg.private)
    timer = setInterval(() => save(true), cfg.minutes * 60000);
  if (process.platform === "win32" && app.isPackaged)
    app.setLoginItemSettings({ openAtLogin: cfg.login });
  globalShortcut.unregisterAll();
  conflicts = [];
  const actions = ["save", "restore", "Time Machine", "Ask RewindOS"];
  cfg.keys.forEach((key, i) => {
    let combo = "Control+Alt+" + key;
    if (
      !globalShortcut.register(combo, () =>
        actions[i] === "save" ? save().catch(showError) : action(actions[i]),
      )
    )
      conflicts.push(combo);
  });
  tray.setContextMenu(
    Menu.buildFromTemplate([
      { label: "Open RewindOS", click: () => action("Overview") },
      {
        label: "Save snapshot",
        click: () => save().catch(showError),
        enabled: !cfg.private,
      },
      { label: "Review last workspace", click: () => action("restore") },
      {
        label: cfg.auto
          ? "Pause automatic snapshots"
          : "Resume automatic snapshots",
        enabled: !cfg.private,
        click: () =>
          call("config", { auto: !cfg.auto })
            .then(configure)
            .then(() => win.webContents.send("action", "refresh"))
            .catch(showError),
      },
      { label: "Settings", click: () => action("Settings") },
      { label: "Exit", click: () => app.quit() },
    ]),
  );
}
function showError(e) {
  dialog.showErrorBox("RewindOS", e.message);
}
if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on("second-instance", () => win?.show());
  app.on("before-quit", (e) => {
    if (!child || closing) return;
    e.preventDefault();
    closing = true;
    clearInterval(timer);
    call("exit")
      .catch(() => {})
      .finally(() => app.quit());
  });
  app
    .whenReady()
    .then(async () => {
      const root = path.resolve(__dirname, "../..");
      const dir = app.getPath("userData");
      child = spawn(
        app.isPackaged
          ? path.join(process.resourcesPath, "engine", "rewind-engine.exe")
          : process.env.REWIND_PYTHON || "python",
        app.isPackaged ? [dir] : ["-m", "engine.main", dir],
        {
          cwd: app.isPackaged ? dir : root,
          windowsHide: true,
          stdio: ["pipe", "pipe", "inherit"],
        },
      );
      function fail() {
        for (const p of pending.splice(0))
          p.reject(Error("Engine disconnected"));
        child = null;
        clearInterval(timer);
        if (!closing) win?.webContents.send("action", "refresh");
      }
      child.on("error", fail);
      child.on("close", fail);
      child.stdin.on("error", fail);
      readline.createInterface({ input: child.stdout }).on("line", (line) => {
        const p = pending.shift();
        if (!p) return;
        try {
          const r = JSON.parse(line);
          if (r.error) p.reject(Error(r.error));
          else p.resolve(r.value);
        } catch (e) {
          p.reject(e);
        }
      });
      win = new BrowserWindow({
        width: 1220,
        height: 810,
        minWidth: 920,
        minHeight: 650,
        backgroundColor: "#09090b",
        titleBarStyle: "hidden",
        titleBarOverlay: {
          color: "#111113",
          symbolColor: "#fafafa",
          height: 36,
        },
        webPreferences: {
          preload: path.join(__dirname, "preload.cjs"),
          sandbox: true,
          contextIsolation: true,
          nodeIntegration: false,
        },
      });
      win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
      win.webContents.on("will-navigate", (e) => e.preventDefault());
      win.webContents.session.setPermissionRequestHandler((a, b, cb) =>
        cb(false),
      );
      win.on("close", (e) => {
        if (!closing) {
          e.preventDefault();
          win.hide();
        }
      });
      win.on("session-end", () => {
        closing = true;
        call("exit").catch(() => {});
      });
      tray = new Tray(
        nativeImage.createFromPath(path.join(__dirname, "icon.png")),
      );
      tray.setToolTip("RewindOS");
      tray.on("double-click", () => win.show());
      ipcMain.handle("request", async (e, op, d) => {
        if (
          e.senderFrame !== win.webContents.mainFrame ||
          !d ||
          typeof d !== "object" ||
          JSON.stringify(d).length > 64000
        )
          throw Error("Invalid request");
        if (
          ![
            "state",
            "live",
            "read",
            "save",
            "profile",
            "config",
            "delete",
            "dismiss",
            "key",
            "name",
            "fav",
            "export",
            "search",
            "restore",
          ].includes(op)
        )
          throw Error("Unsupported operation");
        if (
          ["read", "profile", "delete", "name", "fav", "restore"].includes(
            op,
          ) &&
          (!Number.isSafeInteger(d.id) ||
            (d.id < 1 && !(d.id === -1 && op === "delete")))
        )
          throw Error("Invalid snapshot");
        if (
          op === "restore" &&
          (!Number.isSafeInteger(d.index) ||
            d.index < 0 ||
            typeof d.first !== "boolean")
        )
          throw Error("Invalid item");
        if (op === "save") return save();
        if (op === "config") {
          if (
            d.keys &&
            (!Array.isArray(d.keys) ||
              d.keys.length !== 4 ||
              !d.keys.every((k) => typeof k === "string" && /^[A-Z]$/.test(k)))
          )
            throw Error("Choose four letters");
          await call(op, d);
          await configure();
          return;
        }
        if (op === "export") {
          const { filePath } = await dialog.showSaveDialog(win, {
            defaultPath: "workspaces.json",
          });
          if (filePath)
            await fs.promises.writeFile(
              filePath,
              JSON.stringify(await call("export"), null, 2),
              { flag: "wx" },
            );
          return;
        }
        if (op === "state")
          return {
            ...(await call(op)),
            conflicts,
            lastError,
            packaged: app.isPackaged,
          };
        return call(op, d);
      });
      await configure();
      await win.loadFile(path.join(__dirname, "../dist/index.html"));
    })
    .catch((e) => {
      showError(e);
      app.quit();
    });
}
