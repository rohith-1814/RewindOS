# Validation and troubleshooting

## Before distributing a build

- [ ] Run the Test and Build scripts on Windows 10 and 11 x64. Install as a standard user and verify uninstall preserves unrelated files.
- [ ] Test both offline launch paths. Measure from launch to usable overview, 10-minute idle CPU and working set across all processes, and capture latency over 30 saves. Targets are under 3 seconds, 2% CPU, 200 MB and 2 seconds respectively.
- [ ] Check normal, maximized and minimized windows. Disconnect a secondary screen, change scaling and verify restored windows remain accessible.
- [ ] Save Explorer, a test PDF and a classic console. Move the file. Confirm the missing-file message, restore the file and retry. Confirm commands never replay.
- [ ] Save twice with unchanged windows. Check object count and verify reusing an open window. Test partial restore and cancellation.
- [ ] Pair each companion separately. Verify private tabs, excluded folders, URL parameters and paused captures are absent from exported test JSON. Inspect the export only on a safe device.
- [ ] Test a one-minute timer, shortcut collision, private mode, tray shutdown, startup opt-in and retention with favourites.
- [ ] In a disposable account with all work saved, end the RewindOS process tree in Task Manager. Relaunch and review the latest save. Repeat using tray Exit and verify no recovery prompt.
- [ ] Test missing model fallback, offline queue, denied S3 access and authenticated archive download in an isolated test environment.

## Reproducing portable tests

Use Python 3.12 with engine/requirements.txt, pytest and cryptography installed. From the repository root run these commands.

```sh
python -m pytest -q
python scripts/protocol_smoke.py
python -m scripts.benchmark
npm --prefix desktop ci
npm --prefix desktop test
npm --prefix desktop run build
python -m pip install playwright
python -m playwright install chromium
python -m scripts.ui_smoke
```

The renderer smoke uses Playwright routing, a temporary SQLite database and a synthetic window. It does not exercise Electron IPC. Set CHROMIUM to an existing executable to override the Playwright binary. The benchmark uses 1,000 writes with the same 20 synthetic items. One Linux run yielded 0.45 ms median, 0.66 ms p95, 4.22 ms for timeline listing and 3,592,192 database bytes. These measurements exclude Win32, rendering, model loading and network operations.

## Troubleshooting

| Symptom | Check |
|---|---|
| No engine | Run from repository root. Verify Python 3.12, REWIND_PYTHON and pywin32 installation. Check terminal errors. |
| Empty capture | Confirm private mode is off, check exclusions and use ordinary visible apps at the same privilege level. |
| No browser sites | Enable companions, verify pairing, wait 75 seconds and refresh Overview. Check port 47631 is free before launch. |
| Unexpected recovery | Closing hides the window. Use tray Exit. Forced shutdown can interrupt the final marker. |
| No shortcut | Check Settings for conflicts and choose a different single letter. |
| Build stops | Check npm and Electron download access, Python launcher and NSIS download access. Do not bypass organizational security controls. |
| Export fails | Choose a new filename. Existing files are protected. |
