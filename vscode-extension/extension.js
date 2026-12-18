const v = require("vscode");
exports.activate = (c) => {
  async function send() {
    const key = await c.secrets.get("key");
    if (!key) return;
    const paths = (v.workspace.workspaceFolders || [])
      .filter((f) => f.uri.scheme === "file")
      .map((f) => f.uri.fsPath);
    await fetch("http://127.0.0.1:47631/feed", {
      method: "POST",
      redirect: "error",
      headers: { Authorization: "Bearer " + key },
      body: JSON.stringify(["code", paths]),
    }).catch(() => {});
  }
  c.subscriptions.push(
    v.commands.registerCommand("rewind.pair", async () => {
      const key = await v.window.showInputBox({
        password: true,
        prompt: "RewindOS pairing key",
      });
      if (key?.length === 64) {
        await c.secrets.store("key", key);
        await send();
      }
    }),
  );
  const timer = setInterval(send, 20000);
  c.subscriptions.push({ dispose: () => clearInterval(timer) });
  send();
};
