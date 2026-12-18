import datetime as dt, re, json


def search(db, query):
    from dateparser import parse

    q = query.lower().strip()
    today = dt.date.today()
    match = re.search(
        r"yesterday|today|last (?:week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|(?:one|two|three|\d+) days? ago",
        q,
    )
    start = end = None
    if match:
        term = match[0]
        q = q.replace(term, "")
        if term == "last week":
            start = today - dt.timedelta(days=today.weekday() + 7)
            end = start + dt.timedelta(days=6)
        elif term.startswith("last"):
            day = "monday tuesday wednesday thursday friday saturday sunday".split().index(
                term[5:]
            )
            start = end = today - dt.timedelta(days=(today.weekday() - day) % 7 or 7)
        else:
            parsed = parse(
                term.replace("two", "2").replace("one", "1").replace("three", "3"),
                languages=["en"],
            )
            if parsed:
                start = end = parsed.date()
    terms = [
        w
        for w in re.findall(r"\w+", q)
        if w
        not in "find show me the i was on my opened visited from a an workspace restore working repository project".split()
    ]
    scores = []
    docs = []
    keys = []
    for r in db.rows():
        if start and not start <= dt.date.fromtimestamp(r["ts"]) <= end:
            continue
        body = (
            r["name"]
            + " "
            + " ".join(x["app"] + " " + x["path"] for x in db.read(r["id"]))
        ).lower()
        docs.append(body)
        keys.append(r["id"])
        score = sum(("code" if w == "coding" else w) in body for w in terms)
        if score or not terms:
            scores.append((score, r["id"]))
    found = [i for _, i in sorted(scores, reverse=True)]
    import os

    if docs and terms and os.getenv("REWIND_MODEL"):
        try:
            from engine.semantic import rank

            for idx, _ in rank(" ".join(terms), docs):
                if keys[idx] not in found:
                    found.append(keys[idx])
        except Exception:
            pass
    return found
