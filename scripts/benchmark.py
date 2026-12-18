from engine.database.store import Store
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from statistics import median

with TemporaryDirectory() as root:
    file = Path(root) / "bench.db"
    db = Store(file)
    items = [
        dict(app=f"app{i}", rect=[0, 0, 800, 600], path="", kind="app")
        for i in range(20)
    ]
    samples = []
    for _ in range(1000):
        start = perf_counter()
        db.save(items, "bench")
        samples.append(1000 * (perf_counter() - start))
    start = perf_counter()
    assert len(db.rows()) == 1000
    print(
        "median write ms %.2f, p95 %.2f, list ms %.2f, bytes %d"
        % (
            median(samples),
            sorted(samples)[949],
            1000 * (perf_counter() - start),
            file.stat().st_size,
        )
    )
    db.db.dispose()
