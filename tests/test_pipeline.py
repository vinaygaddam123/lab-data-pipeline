from fastapi.testclient import TestClient

from mock_api.app import EXPERIMENTS, app
from pipeline.extract import fetch_experiments
from pipeline.transform import flatten

client = TestClient(app)


def test_pagination_returns_every_experiment():
    assert len(fetch_experiments("", "demo-token", client=client)) == len(EXPERIMENTS)


def test_incremental_filter():
    since = sorted(e["modifiedAt"] for e in EXPERIMENTS)[-5]
    got = fetch_experiments("", "demo-token", modified_since=since, client=client)
    assert all(e["modifiedAt"] > since for e in got) and len(got) < len(EXPERIMENTS)


def test_bad_token_is_rejected():
    import pytest
    with pytest.raises(Exception, match="401"):      # 401 Unauthorized, not retried
        fetch_experiments("", "wrong", client=client)


def test_flatten_links_tables_and_counts_issues():
    raw = [{"id": "e1", "name": "x", "fields": {"species": {"value": "A"}}, "createdAt": "2026-01-01T00:00:00",
            "modifiedAt": "2026-01-02T00:00:00",
            "samples": [{"id": "s1", "explant": "leaf", "status": "rooted", "measurements": [
                {"type": "gfp", "value": 1.0, "unit": "RFU", "measured_at": "2026-01-08"},
                {"type": "gfp", "value": 1.0, "unit": "RFU", "measured_at": "2026-01-08"},   # duplicate
                {"type": "gfp", "value": None, "unit": "RFU", "measured_at": "2026-01-15"}]}]}]
    exps, samples, measures, issues = flatten(raw)
    assert exps[0]["species"] == "A" and samples[0]["experiment_id"] == "e1"
    assert len(measures) == 2 and issues == {"missing_measure_values": 1, "duplicate_measures": 1}
