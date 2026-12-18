"""Exercise built renderer over an isolated Python backend without accessing user windows."""

from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
import os
from engine.main import Engine

with TemporaryDirectory() as tmp, sync_playwright() as pw:
    e = Engine(Path(tmp))

    def rpc(op, data):
        if op == "state":
            return dict(e.call(op, data), conflicts=[], packaged=False)
        if op == "live":
            return []
        if op == "save":
            return e.db.save(
                [
                    dict(
                        app="editor",
                        path="",
                        exe="absent.exe",
                        kind="app",
                        rect=[20, 50, 900, 500],
                        work=[0, 0, 1024, 768],
                    )
                ],
                "Test session",
            )
        return e.call(op, data)

    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page()
    page.set_default_timeout(4000)
    page.expose_function("rpc", rpc)
    page.add_init_script(
        "window.rewind={call:(op,d={})=>window.rpc(op,d),listen:()=>{}}"
    )
    errors = []
    page.on("pageerror", lambda err: (print(err.stack), errors.append(str(err))))
    page.on("console", lambda msg: print(msg.text[:250]))
    page.route(
        "http://localhost/**",
        lambda r: r.fulfill(path=Path("desktop/dist") / r.request.url.split("/", 3)[3]),
    )
    page.goto("http://localhost/index.html")

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    click("Save snapshot")
    click("Review last snapshot")
    click("Restore selected (1)")
    page.get_by_text("Missing executable", exact=False).first.wait_for()
    click("Save profile")
    click("Profiles")
    page.get_by_text("Test session", exact=True).first.wait_for()
    for name in [
        "Ask RewindOS",
        "Analytics",
        "Privacy",
        "Cloud backup",
        "Settings",
        "Time Machine",
    ]:
        click(name)
    click("Favourite")
    click("Favourites")
    page.get_by_text("Test session", exact=True).first.wait_for()
    assert not errors, errors
    browser.close()
    e.db.db.dispose()
    print("Renderer smoke passed")
