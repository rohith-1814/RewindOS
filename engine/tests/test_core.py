from engine.database.store import Store
from engine.windows import fit, restore, permitted
import pytest


def test_snapshot(tmp_path):
    path = tmp_path / "test.db"
    s = Store(path)
    i = s.save([{"app": "demo"}] * 2, "session")
    s.db.dispose()
    s = Store(path)
    assert len(s.read(i)) == 2
    with s.db.connect() as c:
        assert c.exec_driver_sql("select count(*) from objects").scalar() == 1
    s.clean(5, i)
    assert not s.rows()


def test_crash(tmp_path):
    s = Store(tmp_path / "test")
    assert not s.session()
    assert s.session()
    s.end()
    assert not s.session()


def test_layout():
    assert fit((-1000, 0, 0, 800), (-1000, 0, 0, 800), (0, 0, 500, 400)) == (
        0,
        0,
        500,
        400,
    )


def test_privacy():
    assert not permitted({"app": "Chrome"}, "chrome")


def test_missing():
    with pytest.raises(ValueError, match="executable"):
        restore(dict(exe="missing.exe", path="", kind="app"), {}, set())


def test_document(tmp_path):
    exe = tmp_path / "a.exe"
    exe.touch()
    with pytest.raises(ValueError, match="Missing file"):
        restore(dict(exe=str(exe), path="missing.pdf", kind="document"), {}, set())


def test_bridge():
    import urllib.request as u, json
    from engine.bridge import Bridge

    b = Bridge("secret")
    b.start(0)
    b.enabled = True
    req = u.Request(
        "http://127.0.0.1:%d/feed" % b.server.server_port,
        json.dumps(
            [
                "chrome",
                ["https://example.org/private?token=a", "https://bob:test@example.org"],
            ]
        ).encode(),
    )
    try:
        with pytest.raises(u.HTTPError):
            u.urlopen(req)
        req.add_header("Authorization", "Bearer secret")
        assert u.urlopen(req).status == 204
        assert b.feeds() == {"chrome": ["https://example.org/"]}
    finally:
        b.server.shutdown()


def test_offline(tmp_path):
    from engine.main import Engine

    e = Engine(tmp_path)
    try:
        i = e.db.save([dict(app="code", path="AWS")], "Study")
        assert e.call("search", {"q": "show my coding workspace today"}) == [i]
        e.call("config", {"private": True})
        with pytest.raises(ValueError):
            e.call("save", {})
        e.call("profile", dict(id=i, selection=[0], name="Coding"))
        assert len(e.call("export", {})) == 2
        e.call("delete", {"id": -1})
        assert not e.call("state", {})["rows"]
    finally:
        if not e.error:
            e.bridge.server.shutdown()


def test_backup(tmp_path):
    from engine.backup import encrypt, decrypt, flush
    from cryptography.exceptions import InvalidTag

    body = encrypt(b"[]", "temporary-test-only")
    assert decrypt(body, "temporary-test-only") == b"[]"
    with pytest.raises(InvalidTag):
        decrypt(body, "wrong")

    class Offline:
        def put_object(self, **kwargs):
            raise OSError()

    file = tmp_path / "item.rwo"
    file.write_bytes(body)
    with pytest.raises(OSError):
        flush(Offline(), "test", "user/", tmp_path)
    assert file.exists()


def test_expiry_and_rollback(tmp_path):
    s = Store(tmp_path / "test")
    with pytest.raises(TypeError):
        s.save([{}, object()], "invalid")
    assert not s.rows()
    first = s.save([{}], "auto")
    second = s.save([{}], "profile", True)
    third = s.save([{}], "star")
    with s.db.begin() as c:
        c.exec_driver_sql("update snapshots set ts=1")
        c.exec_driver_sql("update snapshots set fav=1 where id=?", (third,))
    s.clean(1)
    assert not s.read(first) and s.read(second) and s.read(third)
    s.db.dispose()


def test_excluded_folder():
    assert not permitted(dict(path=r"C:\Work\Secret\notes.txt"), r"c:\work\secret")


def test_existing_window_and_launch(monkeypatch, tmp_path):
    import engine.windows as w
    from types import SimpleNamespace

    exe = tmp_path / "editor.exe"
    exe.touch()
    screen = (0, 0, 1200, 800)
    opened = [(1, str(exe), None)]
    moved = []
    monkeypatch.setattr(
        w,
        "gui",
        SimpleNamespace(SetWindowPlacement=lambda h, args: moved.append((h, args))),
        raising=False,
    )
    monkeypatch.setattr(w, "monitors", lambda: [screen])
    monkeypatch.setattr(w, "windows", lambda: iter(opened))
    monkeypatch.setattr(
        w, "launch", lambda args, cwd: opened.append((2, args[0], None))
    )
    item = dict(
        app="editor",
        exe=str(exe),
        path="",
        kind="app",
        work=screen,
        state=3,
        rect=(10, 10, 800, 600),
    )
    used = set()
    assert w.restore(item, {}, used) == "Layout applied"
    assert len(opened) == 1 and moved[0][1][1] == 3
    assert w.restore(item, {}, used).startswith("Running")
    opened.clear()
    assert w.restore(item, {}, used) == "Layout applied"
    assert moved[-1][0] == 2
