async function update() {
  const { key } = await chrome.storage.local.get("key");
  if (!key) return;
  const urls = [];
  for (const tab of await chrome.tabs.query({})) {
    if (tab.incognito || !/^https?:\/\//.test(tab.url || "")) continue;
    const u = new URL(tab.url);
    if (u.username || u.password) continue;
    urls.push(
      u.origin +
        (u.hostname === "github.com" &&
        /^\/[\w.-]+\/[\w.-]+\/?$/.test(u.pathname)
          ? u.pathname
          : "/"),
    );
  }
  await fetch("http://127.0.0.1:47631/feed", {
    method: "POST",
    redirect: "error",
    headers: { Authorization: "Bearer " + key },
    body: JSON.stringify([
      navigator.userAgent.includes("Edg/") ? "msedge" : "chrome",
      urls,
    ]),
  }).catch(() => {});
}
chrome.alarms.create("heartbeat", { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener(update);
chrome.runtime.onMessage.addListener(() => {
  update();
});
chrome.runtime.onStartup.addListener(update);
