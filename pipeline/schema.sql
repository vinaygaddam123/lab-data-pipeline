-- Relational model for plant transformation experiments (PostgreSQL)
create table if not exists experiments (
    experiment_id  text primary key,
    name           text not null,
    species        text,
    construct      text,
    method         text,
    operator       text,
    created_at     timestamp,
    modified_at    timestamp,
    loaded_at      timestamp default now()
);
create table if not exists samples (
    sample_id      text primary key,
    experiment_id  text not null references experiments(experiment_id) on delete cascade,
    explant        text,
    status         text check (status in ('growing', 'rooted', 'dead', 'transferred'))
);
create table if not exists measurements (
    sample_id      text not null references samples(sample_id) on delete cascade,
    measure_type   text not null,
    measured_at    timestamp not null,
    value          double precision,
    unit           text,
    primary key (sample_id, measure_type, measured_at)
);
create table if not exists load_state (
    source         text primary key,
    last_modified  timestamp
);
