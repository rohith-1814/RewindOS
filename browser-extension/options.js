document.querySelector("button").onclick = async () => {
  const key = document.querySelector("input").value.trim();
  if (key.length !== 64) return;
  await chrome.storage.local.set({ key });
  document.querySelector("output").textContent =
    "Saved. Check connection in RewindOS in one minute.";
  chrome.runtime.sendMessage("refresh");
};
