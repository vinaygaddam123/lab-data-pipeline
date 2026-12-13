"""Run the full pipeline: python -m pipeline.run  (env: LAB_API_URL, LAB_API_TOKEN, DATABASE_URL)"""
import json
import os

from pipeline.extract import fetch_experiments
from pipeline.load import get_engine, last_modified, load
from pipeline.transform import flatten


def main(client=None):
    engine = get_engine(os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/labdata"))
    since = last_modified(engine)                       # incremental: only what changed since last run
    raw = fetch_experiments(os.getenv("LAB_API_URL", "http://localhost:8000"),
                            os.getenv("LAB_API_TOKEN", "demo-token"), since, client=client)
    exps, samples, measures, issues = flatten(raw)
    load(engine, exps, samples, measures)
    report = {"modified_since": since, "experiments": len(exps), "samples": len(samples),
              "measurements": len(measures), **issues}
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    main()
