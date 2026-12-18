import hashlib, json, time
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from alembic.migration import MigrationContext
from alembic.operations import Operations

schema = [
    "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT)",
    "CREATE TABLE sessions(id INTEGER PRIMARY KEY,started REAL,ended REAL)",
    "CREATE TABLE snapshots(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL,name TEXT,fav INTEGER DEFAULT 0, profile INTEGER DEFAULT 0)",
    "CREATE INDEX timeline ON snapshots(profile,ts DESC)",
    "CREATE TABLE objects(hash TEXT PRIMARY KEY,body TEXT)",
    "CREATE TABLE items(snapshot INTEGER REFERENCES snapshots ON DELETE CASCADE, n INTEGER, hash TEXT REFERENCES objects, PRIMARY KEY(snapshot,n))",
    "CREATE INDEX refs ON items(hash)",
    "CREATE TABLE results(ts REAL,app TEXT,detail TEXT,seconds REAL)",
]


class Store:
    def __init__(self, path):
        self.db = create_engine(URL.create("sqlite", database=str(path)))

        @event.listens_for(self.db, "connect")
        def setup(c, _):
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA secure_delete=ON")

        with self.db.begin() as c:
            ctx = MigrationContext.configure(c)
            if not ctx.get_current_revision():
                op = Operations(ctx)
                c.exec_driver_sql("BEGIN")
                for sql in schema:
                    op.execute(sql)
                op.execute(
                    "CREATE TABLE alembic_version(version_num VARCHAR(32) PRIMARY KEY)"
                )
                op.execute("INSERT INTO alembic_version VALUES ('001')")
            elif ctx.get_current_revision() != "001":
                raise ValueError("Unknown database revision")

    def session(self):
        with self.db.begin() as c:
            q = c.exec_driver_sql
            last = q(
                "select started,ended from sessions order by id desc limit 1"
            ).first()
            self.sid = q(
                "insert into sessions(started) values(?)", (time.time(),)
            ).lastrowid
            return last[0] if last and not last[1] else None

    def end(self):
        with self.db.begin() as c:
            c.exec_driver_sql(
                "update sessions set ended=? where id=?", (time.time(), self.sid)
            )

    def get(self, k, default):
        with self.db.connect() as c:
            v = c.exec_driver_sql("select v from settings where k=?", (k,)).scalar()
            return json.loads(v) if v else default

    def set(self, k, v):
        with self.db.begin() as c:
            c.exec_driver_sql("replace into settings values(?,?)", (k, json.dumps(v)))

    def save(self, items, name, profile=False):
        if not items:
            raise ValueError("No supported windows found")
        with self.db.begin() as c:
            q = c.exec_driver_sql
            i = q(
                "insert into snapshots(ts,name,profile) values(?,?,?)",
                (time.time(), name, int(profile)),
            ).lastrowid
            for n, x in enumerate(items):
                body = json.dumps(x, sort_keys=True)
                key = hashlib.sha256(body.encode()).hexdigest()
                q("insert or ignore into objects values(?,?)", (key, body))
                q("insert into items values(?,?,?)", (i, n, key))
            return i

    def read(self, i):
        with self.db.connect() as c:
            return [
                json.loads(r[0])
                for r in c.exec_driver_sql(
                    "select body from items join objects using(hash) where snapshot=? order by n",
                    (i,),
                )
            ]

    def rows(self):
        with self.db.connect() as c:
            return [
                dict(r)
                for r in c.exec_driver_sql(
                    "select *, (select count(*) from items where snapshot=s.id) as size from snapshots s order by ts desc"
                ).mappings()
            ]

    def clean(self, days, i=None):
        with self.db.begin() as c:
            q = c.exec_driver_sql
            if i == -1:
                q("delete from snapshots")
                q("delete from results")
                q("delete from settings where k='queries'")
            elif i:
                q("delete from snapshots where id=?", (i,))
            cutoff = time.time() - days * 86400
            q("delete from snapshots where profile=0 and fav=0 and ts<?", (cutoff,))
            q("delete from results where ts<?", (cutoff,))
            q(
                "delete from objects where not exists(select 1 from items where hash=objects.hash)"
            )
