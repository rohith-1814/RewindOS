import sys, subprocess, tempfile, json

with tempfile.TemporaryDirectory() as folder:
    cmd = sys.argv[1:] or [sys.executable, "-m", "engine.main"]
    for _ in range(2):
        data = "".join(
            json.dumps(dict(op=op, data={})) + "\n" for op in ["state", "exit"]
        )
        proc = subprocess.run(
            [*cmd, folder],
            input=data,
            capture_output=True,
            text=True,
            encoding="utf8",
            check=True,
            timeout=30,
        )
        state = json.loads(proc.stdout.splitlines()[0])["value"]
        assert state["crash"] is None and not state["rows"]
    print("Clean restart passed")
