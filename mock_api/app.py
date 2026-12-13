"""Mock electronic lab notebook API (Benchling-style): paginated REST endpoints returning
nested JSON, with a `modified_since` filter for incremental loads. Synthetic data only.

Run: uvicorn mock_api.app:app --port 8000
"""
import random
from datetime import datetime, timedelta

from fastapi import FastAPI, Header, HTTPException, Query

app = FastAPI(title="Mock Lab Notebook API")
random.seed(5)

SPECIES = ["Epipremnum aureum", "Nicotiana benthamiana", "Arabidopsis thaliana"]
CONSTRUCTS = ["pNEO-001", "pNEO-002", "pNEO-003", "pNEO-004"]
BASE = datetime(2026, 9, 1)


def _make_experiments(n=60):
    exps = []
    for i in range(1, n + 1):
        created = BASE + timedelta(days=random.randint(0, 80))
        samples = []
        for j in range(1, random.randint(3, 8)):
            measures = [{"type": "gfp_fluorescence", "value": round(random.gauss(1200, 400), 1), "unit": "RFU",
                         "measured_at": (created + timedelta(days=7 * k)).isoformat()} for k in range(1, 4)]
            if random.random() < 0.05:
                measures.append({"type": "gfp_fluorescence", "value": None, "unit": "RFU",
                                 "measured_at": (created + timedelta(days=30)).isoformat()})   # missing value
            samples.append({"id": f"smp_{i:03d}_{j}", "explant": random.choice(["leaf", "stem", "callus"]),
                            "status": random.choice(["growing", "rooted", "dead", "transferred"]),
                            "measurements": measures})
        exps.append({
            "id": f"exp_{i:03d}",
            "name": f"Transformation batch {i}",
            "fields": {"species": {"value": random.choice(SPECIES)},
                       "construct": {"value": random.choice(CONSTRUCTS)},
                       "method": {"value": random.choice(["agrobacterium", "biolistic"])},
                       "operator": {"value": f"scientist_{random.randint(1, 6)}"}},
            "createdAt": created.isoformat(),
            "modifiedAt": (created + timedelta(days=random.randint(0, 20))).isoformat(),
            "samples": samples,
        })
    return exps


EXPERIMENTS = _make_experiments()
TOKEN = "demo-token"


@app.get("/api/v2/experiments")
def list_experiments(authorization: str = Header(default=""), page_size: int = Query(20, le=50),
                     next_token: str | None = None, modified_since: str | None = None):
    if authorization != f"Bearer {TOKEN}":
        raise HTTPException(401, "invalid token")
    items = EXPERIMENTS
    if modified_since:
        items = [e for e in items if e["modifiedAt"] > modified_since]
    start = int(next_token or 0)
    page = items[start:start + page_size]
    nxt = str(start + page_size) if start + page_size < len(items) else None
    return {"experiments": page, "nextToken": nxt}
