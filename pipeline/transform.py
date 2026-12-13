"""Transform: flatten nested JSON into three tables and report data-quality issues."""


def flatten(experiments: list[dict]) -> tuple[list, list, list, dict]:
    exps, samples, measures = [], [], []
    issues = {"missing_measure_values": 0, "duplicate_measures": 0}
    seen = set()
    for e in experiments:
        f = e.get("fields", {})
        exps.append({"experiment_id": e["id"], "name": e["name"],
                     "species": f.get("species", {}).get("value"),
                     "construct": f.get("construct", {}).get("value"),
                     "method": f.get("method", {}).get("value"),
                     "operator": f.get("operator", {}).get("value"),
                     "created_at": e["createdAt"], "modified_at": e["modifiedAt"]})
        for s in e.get("samples", []):
            samples.append({"sample_id": s["id"], "experiment_id": e["id"],
                            "explant": s.get("explant"), "status": s.get("status")})
            for m in s.get("measurements", []):
                key = (s["id"], m["type"], m["measured_at"])
                if key in seen:
                    issues["duplicate_measures"] += 1
                    continue
                seen.add(key)
                if m.get("value") is None:
                    issues["missing_measure_values"] += 1
                measures.append({"sample_id": s["id"], "measure_type": m["type"],
                                 "measured_at": m["measured_at"], "value": m.get("value"), "unit": m.get("unit")})
    return exps, samples, measures, issues
