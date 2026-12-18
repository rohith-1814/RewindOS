# RewindOS

**Never lose where you left off.**

A local workspace history and selective relaunch tool for Windows 10/11 x64. This is a development build. The portable tests ran on Linux. Live Windows automation, the installer, companions, model loading and AWS access still need validation. Use a non-sensitive test account first.

## Run from source

Extract the ZIP first. Open PowerShell in the directory containing this README. Install Python 3.12 x64 with the Windows py launcher and Node.js 24 with npm. Use a normal user account. Initial setup downloads dependencies and Electron.

```powershell
.\scripts\windows.ps1 Run
```

The script creates a local virtual environment, installs dependencies, runs tests, builds the renderer and starts Electron. After setup, launch offline from the same folder without reinstalling dependencies.

```powershell
$env:REWIND_PYTHON = (Resolve-Path .venv\Scripts\python.exe).Path
npm.cmd --prefix desktop start
```

Run ` .\scripts\windows.ps1 Test ` for tests and a renderer build. Run ` .\scripts\windows.ps1 Build ` for a PyInstaller engine, protocol smoke test and unsigned per-user NSIS installer in `desktop/release`. The build needs internet access. The GitHub Actions workflow uses a Windows runner and retains its installer artifact. No binaries are distributed here.

## First session and interview demo

1. Close sensitive workspaces. The engine reads visible window metadata on startup. Automatic saves default to five minutes. Choose **Privacy → Private mode** to suspend both manual and automatic capture. Pausing auto alone leaves manual and live overview available.
2. In Privacy, add excluded executable names, domains or full directory substrings, one per line. Click outside the field. Rules match case-insensitively. Previously saved records remain until removed. Set retention before capturing. Shortening it can immediately expire unstarred history.
3. Open Explorer in a test folder and a normal desktop app. Arrange them, save, then open Time Machine. Select a row, inspect paths and layout, rename it and star it. A profile copies selected items by reference. Type or choose a preset name in the name field and click Save profile.
4. Move a window and save again. Compare with the earlier snapshot. Close only your saved test document. Review the first snapshot and restore selected items. Uncheck anything untrusted. Existing apps stay open. Failed items remain selected for retry. Stop takes effect between items.
5. Search for “Explorer today”. Show Analytics and describe why a successful launch request cannot prove a document loaded. Exit via tray to mark the session clean. Closing the window hides it. See the [Windows checklist](docs/windows.md) for the interruption demo.
6. The default Ctrl + Alt shortcuts are S for save, R for last review, T for timeline and F for search. Change the letter under Settings. Conflicting shortcuts are listed there.

## Optional integrations

Enable companions in Settings. Reveal the pairing key only in private. The key authorizes metadata submission. The SQLite database, browser extension storage and plaintext JSON exports are sensitive. Protect the Windows account and disk. Keep the loopback port available only to the intended engine. A local process able to bind the port while the engine is off could receive companion updates. Disable companions in their host applications when unused.

- Chrome or Edge — open chrome://extensions or edge://extensions, enable Developer mode and load the browser-extension directory unpacked. In extension options paste the key and pair. Check Settings after a minute. Regular HTTP(S) sites are collapsed to origins with port removed. Only two-part GitHub paths are retained. Query strings, fragments, credentials and private tabs are omitted. Multiple tabs on the same site often become one entry. Reopening uses a browser executable and the default profile, without original order, grouping or scroll position.
- VS Code — copy vscode-extension into your user .vscode/extensions/rewindos.rewindos-local-1.0.0 folder, restart VS Code and run “RewindOS: Pair local engine” from the command palette. Enter the key. Local project folders are announced every 20 seconds. Closing a folder can leave a short stale interval. After configuration changes wait for the next heartbeat.
- Semantic search — source runs only. Install sentence-transformers and faiss-cpu into .venv, set REWIND_MODEL to a trusted local Sentence Transformers model directory before launching. Embeddings are created in memory per search. Missing dependencies or a model error fall back to keyword ranking. Large histories can delay the single engine worker. Supported date expressions include today, yesterday, last Friday, last week and two days ago.
- [Optional encrypted archive CLI](docs/backup.md) operates separately from the desktop.

## Recovery boundaries

- Windows API adapter stores executable path, placement, state and monitor work areas for accessible visible unowned windows. Known browsers and VS Code require the companions. App names substitute for raw titles. No screenshots, clipboard, keystrokes, browser databases, session cookies or historical terminal commands are collected. File and folder names, domains, project paths and search terms may themselves be sensitive.
- Explorer COM supports local drive paths. Notepad and SumatraPDF support a single absolute .txt, .md or .pdf launch argument when the process exposes it. Modern tabbed apps may expose no usable path or retain an old argument. Classic visible cmd, powershell and pwsh processes use their accessible current directory. Windows Terminal tabs, UWP, elevated, hidden, virtual-desktop and multi-profile windows have limited coverage. Minimized windows use normal placement coordinates in previews. Per-monitor DPI, taskbar changes and ambiguous same-app windows require live validation.
- Review paths every time. A program at a saved path may have changed. Restoration can start programs and move existing windows. It never closes others or recovers unsaved edits, arbitrary process memory, authenticated sessions or internal application state. Session markers detect an unclean RewindOS exit, not individual app crashes. Windows shutdown may interrupt the clean marker.
- Local storage uses SQLite under Electron userData, shown in Settings. The size threshold checks occupied pages before snapshot writes. It is a soft stop. Profiles and logs can grow beyond it. SQLite may reuse freed pages without reducing file size. Erasing history removes profiles, results and queries but retains preferences, pairing and session markers. It cannot remove exports or backups.
- See [architecture and API](docs/architecture.md), [test and troubleshooting guide](docs/windows.md) and [progress](TASKS.md).

## Try the browser demo

Download [RewindOS-Test.html](demo/RewindOS-Test.html) using GitHub's Download raw file button and open it in Chrome. Choose Save snapshot, Simulate crash, Review & recover, then Restore selected. This demo runs the renderer with in-memory sample data and simulated windows. Reloading clears the demo. It cannot access desktop windows or exercise Windows IPC.
