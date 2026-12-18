import json, sys, time, secrets, os, getpass
from pathlib import Path
from engine.database.store import Store
from engine.windows import capture, restore, permitted
from engine.bridge import Bridge
from engine.search import search


class Engine:
    def __init__(self, root):
        root.mkdir(parents=True, exist_ok=True)
        self.file = root / "history.sqlite"
        self.db = d = Store(self.file)
        self.crash = d.session()
        self.cfg = d.get(
            "prefs",
            dict(
                auto=True,
                minutes=5,
                days=30,
                rules="",
                private=False,
                integrations=False,
                login=False,
                notify=False,
                light=False,
                keys=["S", "R", "T", "F"],
            ),
        )
        self.cfg.setdefault("maxMB", 1024)
        self.used = set()
        self.bridge = Bridge(d.get("key", secrets.token_hex(32)))
        d.set("key", self.bridge.key)
        self.error = ""
        try:
            self.bridge.start()
        except OSError:
            self.error = "Companion port unavailable"
        self.update()

    def update(self):
        self.bridge.enabled = self.cfg["integrations"] and not self.cfg["private"]
        self.bridge.data.clear()
        self.bridge.projects = {}
        self.db.clean(self.cfg["days"])

    def call(self, op, a):
        d = self.db
        i = a.get("id", 0)
        cfg = self.cfg
        if op == "exit":
            d.end()
            return
        if op == "state":
            with d.db.connect() as c:
                results = [
                    dict(r)
                    for r in c.exec_driver_sql(
                        "select app,detail,count(*) n,avg(seconds) duration from results group by app,detail"
                    ).mappings()
                ]
                apps = [
                    list(r)
                    for r in c.exec_driver_sql(
                        "select json_extract(body,'$.app'),count(distinct snapshot) from items join objects using(hash) join snapshots on snapshot=id where profile=0 group by 1 order by 2 desc limit 12"
                    )
                ]
            return dict(
                rows=d.rows(),
                cfg=cfg,
                crash=self.crash,
                user=getpass.getuser(),
                bytes=self.file.stat().st_size,
                file=str(self.file),
                feeds=list(self.bridge.feeds()),
                error=self.error,
                results=results,
                apps=apps,
                queries=d.get("queries", []),
            )
        if op == "key" and cfg["integrations"]:
            return self.bridge.key
        if op == "dismiss":
            self.crash = None
            return
        if op == "config":
            new = {**cfg, **a}
            if (
                not 1 <= new["maxMB"] <= 100000
                or any(k not in cfg or type(v) != type(cfg[k]) for k, v in a.items())
                or not 1 <= new["minutes"] <= 1440
                or not 1 <= new["days"] <= 3650
            ):
                raise ValueError(
                    "Use a limit of 1–100000 MB, whole minutes 1–1440 and days 1–3650"
                )
            self.cfg = new
            d.set("prefs", new)
            self.update()
            return
        if op in ("save", "live"):
            if cfg["private"]:
                raise ValueError("Private mode enabled")
            items = capture(cfg["rules"], self.bridge.feeds())
            if op == "live":
                return items
            d.clean(cfg["days"])
            with d.db.connect() as c:
                used = (
                    c.exec_driver_sql("pragma page_count").scalar()
                    - c.exec_driver_sql("pragma freelist_count").scalar()
                ) * c.exec_driver_sql("pragma page_size").scalar()
                if used >= cfg["maxMB"] * 1048576:
                    raise ValueError(
                        "Storage limit reached. Delete old snapshots or increase the limit."
                    )
            return d.save(
                items, "Automatic snapshot" if a.get("auto") else "Manual snapshot"
            )
        if op == "read":
            return d.read(i)
        if op == "delete":
            d.clean(cfg["days"], i)
            self.crash = None
            return
        if op == "profile":
            items = d.read(i)
            return d.save([items[j] for j in a["selection"]], a["name"][:80], True)
        if op in ("name", "fav"):
            with d.db.begin() as c:
                if op == "fav":
                    c.exec_driver_sql("update snapshots set fav=1-fav where id=?", (i,))
                else:
                    c.exec_driver_sql(
                        "update snapshots set name=? where id=?", (a["name"][:80], i)
                    )
            return
        if op == "restore":
            if a["first"]:
                self.used.clear()
            x = d.read(i)[a["index"]]
            start = time.monotonic()
            try:
                if not permitted(x, cfg["rules"]):
                    raise ValueError("Excluded by privacy rules")
                detail = restore(x, self.bridge.feeds(), self.used)
            except Exception as e:
                detail = "Failed • " + (
                    str(e) if type(e) == ValueError else type(e).__name__
                )
            with d.db.begin() as c:
                c.exec_driver_sql(
                    "insert into results values(?,?,?,?)",
                    (time.time(), x["app"], detail, time.monotonic() - start),
                )
            return detail
        if op == "search":
            q = a["q"][:200]
            if not cfg["private"]:
                d.set(
                    "queries",
                    list(dict.fromkeys([q] + d.get("queries", [])))[:8] if q else [],
                )
            return search(d, q) if q else []
        if op == "export":
            return [{**r, "items": d.read(r["id"])} for r in d.rows()]
        raise ValueError("Unknown action")


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf8")
    sys.stdout.reconfigure(encoding="utf8")
    engine = Engine(Path(sys.argv[1]))
    for line in sys.stdin:
        try:
            req = json.loads(line)
            print(
                json.dumps(dict(value=engine.call(req["op"], req["data"]))), flush=True
            )
            if req["op"] == "exit":
                break
        except Exception as e:
            print(
                json.dumps(
                    dict(
                        error=(
                            str(e)
                            if type(e) in (RuntimeError, ValueError)
                            else type(e).__name__
                        )
                    )
                ),
                flush=True,
            )
