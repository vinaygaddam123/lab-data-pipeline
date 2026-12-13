"""Load: idempotent upserts into PostgreSQL (rerunning never creates duplicates)."""
from pathlib import Path

from sqlalchemy import create_engine, text

UPSERTS = {
    "experiments": """insert into experiments (experiment_id, name, species, construct, method, operator, created_at, modified_at)
        values (:experiment_id, :name, :species, :construct, :method, :operator, :created_at, :modified_at)
        on conflict (experiment_id) do update set name = excluded.name, species = excluded.species,
            construct = excluded.construct, method = excluded.method, operator = excluded.operator,
            modified_at = excluded.modified_at, loaded_at = now()""",
    "samples": """insert into samples (sample_id, experiment_id, explant, status)
        values (:sample_id, :experiment_id, :explant, :status)
        on conflict (sample_id) do update set explant = excluded.explant, status = excluded.status""",
    "measurements": """insert into measurements (sample_id, measure_type, measured_at, value, unit)
        values (:sample_id, :measure_type, :measured_at, :value, :unit)
        on conflict (sample_id, measure_type, measured_at) do update set value = excluded.value""",
}


def get_engine(url: str):
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.exec_driver_sql(Path(__file__).with_name("schema.sql").read_text())
    return engine


def last_modified(engine) -> str | None:
    with engine.connect() as conn:
        v = conn.execute(text("select last_modified from load_state where source = 'experiments'")).scalar()
    return v.isoformat() if v else None


def load(engine, exps, samples, measures):
    with engine.begin() as conn:                       # one transaction: all or nothing
        for table, rows in (("experiments", exps), ("samples", samples), ("measurements", measures)):
            if rows:
                conn.execute(text(UPSERTS[table]), rows)
        if exps:
            conn.execute(text("""insert into load_state values ('experiments', :m)
                                 on conflict (source) do update set last_modified = greatest(load_state.last_modified, excluded.last_modified)"""),
                         {"m": max(e["modified_at"] for e in exps)})
