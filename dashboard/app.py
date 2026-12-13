"""Streamlit dashboard on the lab database.
Run: streamlit run dashboard/app.py   (env: DATABASE_URL)"""
import os

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine

engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/labdata"))
st.title("Plant transformation experiments")

survival = pd.read_sql("""
    select e.species, e.construct, count(*) as samples,
           round(avg(case when s.status in ('rooted', 'transferred') then 1.0 else 0 end), 2) as success_rate
    from samples s join experiments e using (experiment_id)
    group by 1, 2 order by success_rate desc""", engine)
st.subheader("Success rate (rooted or transferred) by species and construct")
st.dataframe(survival, width="stretch")

gfp = pd.read_sql("""
    select e.construct, date_trunc('week', m.measured_at) as week, avg(m.value) as avg_gfp
    from measurements m join samples s using (sample_id) join experiments e using (experiment_id)
    where m.value is not null group by 1, 2 order by 2""", engine)
st.subheader("Average GFP fluorescence per week, by construct")
st.line_chart(gfp.pivot(index="week", columns="construct", values="avg_gfp"))

missing = pd.read_sql("select count(*) as n from measurements where value is null", engine)["n"][0]
st.caption(f"Data quality: {missing} measurements have no value and are excluded from averages.")
