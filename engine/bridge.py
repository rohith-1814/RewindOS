import json, threading, time, secrets, re
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def safe(app, value):
    if not isinstance(value, str) or len(value) > 1024:
        return
    if app == "code":
        if re.fullmatch(r"[a-zA-Z]:\\[^\x00-\x1f]*", value):
            return value
        return
    u = urlsplit(value)
    if (
        u.scheme not in ("http", "https")
        or u.username != None
        or not u.hostname
        or not re.fullmatch("[a-zA-Z0-9.-]+", u.hostname)
    ):
        return
    # Discard arbitrary paths, fragments, queries and credentials.
    path = (
        u.path
        if u.hostname == "github.com"
        and re.fullmatch(r"/[\w.-]{1,39}/[\w.-]{1,80}/?", u.path)
        else "/"
    )
    return f"{u.scheme}://{u.hostname}{path}"


class Bridge:
    def __init__(self, key):
        self.key = key
        self.data = {}
        self.enabled = False

    def feeds(self):
        return {
            a: v
            for a, (ts, v) in self.data.copy().items()
            if self.enabled and time.monotonic() - ts < 75
        }

    def start(self, port=47631):
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                try:
                    self.connection.settimeout(3)
                    if (
                        not bridge.enabled
                        or self.path != "/feed"
                        or not secrets.compare_digest(
                            self.headers.get("Authorization", ""),
                            "Bearer " + bridge.key,
                        )
                    ):
                        return self.send_error(403)
                    n = int(self.headers["Content-Length"])
                    if not 0 < n < 262144:
                        return self.send_error(413)
                    app, values = json.loads(self.rfile.read(n))
                    if app not in ("chrome", "msedge", "code") or not isinstance(
                        values, list
                    ):
                        raise ValueError()
                    items = list(
                        dict.fromkeys(y for x in values if (y := safe(app, x)))
                    )
                    if app == "code":
                        now = time.monotonic()
                        for path in items:
                            bridge.projects[path] = now
                        bridge.projects = {
                            p: t
                            for p, t in bridge.projects.copy().items()
                            if now - t < 60
                        }
                        items = list(bridge.projects)
                    bridge.data[app] = (time.monotonic(), items)
                    self.send_response(204)
                    self.end_headers()
                except Exception:
                    self.send_error(400)

        self.projects = {}
        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
