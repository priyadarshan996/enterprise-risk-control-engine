import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

engine = create_engine("mysql+mysqlconnector://root:109080@localhost/enterprise_risk_control_db")

fo = pd.read_sql("SELECT * FROM front_office_positions", con=engine)
gl = pd.read_sql("SELECT * FROM general_ledger_extract", con=engine)

# 1. Reconciliation & Control Breaks
logs = []

dups = gl[gl.duplicated(subset=["trade_id"])]
for _, r in dups.iterrows():
    logs.append([r["reporting_date"], r["trade_id"], "Duplicate GL Booking", r["gl_ead_usd"], "High", "Product Control"])

gl_clean = gl.drop_duplicates(subset=["trade_id"])
df = pd.merge(fo, gl_clean, on=["trade_id", "reporting_date"], how="left")

missing = df[df["gl_ead_usd"].isna()]
for _, r in missing.iterrows():
    logs.append([r["reporting_date"], r["trade_id"], "Missing in GL", r["ead_usd"], "Critical", "Middle Office"])

matched = df.dropna(subset=["gl_ead_usd"]).copy()

amt_mismatch = matched[(matched["gl_ead_usd"] - matched["ead_usd"]).abs() / matched["ead_usd"] > 0.01]
for _, r in amt_mismatch.iterrows():
    diff = round(abs(r["gl_ead_usd"] - r["ead_usd"]), 2)
    logs.append([r["reporting_date"], r["trade_id"], "Amount Mismatch", diff, "High", "Finance Controllers"])

pd_mismatch = matched[(matched["gl_pd_rate"] - matched["pd_rate"]).abs() > 0.005]
for _, r in pd_mismatch.iterrows():
    logs.append([r["reporting_date"], r["trade_id"], "Stale PD Rating", 0.0, "Medium", "Credit Risk Team"])

log_df = pd.DataFrame(logs, columns=["run_date", "trade_id", "break_category", "variance_usd", "sla_severity", "escalation_team"])
with engine.begin() as conn:
    conn.execute(text("TRUNCATE TABLE exception_audit_log"))
log_df.to_sql("exception_audit_log", con=engine, if_exists="append", index=False)

print(f"Total Errors Found: {len(log_df)}")
print(log_df["break_category"].value_counts())

# 2. Expected Loss & CCAR Stress Scenario
fo["baseline_el"] = fo["ead_usd"] * fo["pd_rate"] * fo["lgd_rate"]

shock = np.where(fo["sector"].isin(["Commercial Real Estate", "Energy"]), 0.025, 0.012)
fo["stressed_pd"] = np.clip(fo["pd_rate"] + shock, 0, 1)
fo["stressed_lgd"] = np.clip(fo["lgd_rate"] * 1.15, 0, 1)
fo["stressed_el"] = fo["ead_usd"] * fo["stressed_pd"] * fo["stressed_lgd"]

fo.to_sql("risk_analytics_mart", con=engine, if_exists="replace", index=False)

daily = fo.groupby("reporting_date")[["ead_usd", "baseline_el", "stressed_el"]].sum()
print("\nDay 1 vs Day 2 Summary:")
print(daily)