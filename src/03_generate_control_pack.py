import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("mysql+mysqlconnector://root:109080@localhost/enterprise_risk_control_db")

mart = pd.read_sql("SELECT * FROM risk_analytics_mart", con=engine)
logs = pd.read_sql("SELECT * FROM exception_audit_log", con=engine)

# 1. Sector-wise Risk & CCAR Stress Summary (Day 2)
d2 = mart[mart["reporting_date"].astype(str) == "2026-12-03"].copy()
d1 = mart[mart["reporting_date"].astype(str) == "2026-12-02"].copy()

sector_summary = d2.groupby("sector", as_index=False).agg(
    trade_count=("trade_id", "count"),
    total_ead_usd=("ead_usd", "sum"),
    avg_pd=("pd_rate", "mean"),
    baseline_el_usd=("baseline_el", "sum"),
    ccar_stressed_el_usd=("stressed_el", "sum")
)

total_d2_ead = sector_summary["total_ead_usd"].sum()
sector_summary["concentration_pct"] = (sector_summary["total_ead_usd"] / total_d2_ead * 100).round(2)
sector_summary["limit_status"] = sector_summary["concentration_pct"].apply(
    lambda x: "RED BREACH (>22%)" if x > 22 else ("AMBER ALERT (>18%)" if x > 18 else "WITHIN LIMIT")
)

# 2. Automated Executive Commentary
el_d1 = d1["baseline_el"].sum()
el_d2 = d2["baseline_el"].sum()
el_diff = el_d2 - el_d1
el_pct = (el_diff / el_d1) * 100
stressed_d2 = d2["stressed_el"].sum()

top_sector = sector_summary.sort_values("baseline_el_usd", ascending=False).iloc[0]["sector"]
critical_breaks = len(logs[logs["sla_severity"] == "Critical"])

commentary = pd.DataFrame({
    "Executive Risk Commentary (Auto-Generated)": [
        f"1. Portfolio Expected Loss moved from ${el_d1:,.0f} to ${el_d2:,.0f} ({el_pct:+.2f}% DoD), led by {top_sector} exposure.",
        f"2. Under CCAR Severely Adverse stress shock, projected Expected Loss rises to ${stressed_d2:,.0f}.",
        f"3. Reconciliation engine flagged {len(logs)} control breaks ({critical_breaks} Critical SLA items) for Middle Office & Controller escalation."
    ]
})

# 3. Export Multi-Tab Excel Control Pack
output_path = "output/Daily_Risk_Control_Pack.xlsx"
with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    commentary.to_excel(writer, sheet_name="Executive_Summary", index=False, startrow=0)
    sector_summary.to_excel(writer, sheet_name="Executive_Summary", index=False, startrow=6)
    logs.to_excel(writer, sheet_name="Exception_Audit_Log", index=False)

print(f"Control Pack generated successfully: {output_path}")
print("\n--- AUTO COMMENTARY ---")
for line in commentary["Executive Risk Commentary (Auto-Generated)"]:
    print(line)