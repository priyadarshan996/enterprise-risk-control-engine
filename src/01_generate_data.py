import numpy as np
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("mysql+mysqlconnector://root:109080@localhost/enterprise_risk_control_db")

np.random.seed(42)

SECTORS = ["Technology", "Healthcare", "Energy", "Commercial Real Estate", "Consumer Retail", "Manufacturing"]
DESKS = ["Corporate Lending", "Leveraged Finance", "Trade Finance", "Securitized Products"]
DATES = ["2026-12-02", "2026-12-03"]

def build_daily_book(rep_date, day_shift=0.0):
    n = 20000
    prefix = "D1" if day_shift == 0 else "D2"
    trade_ids = [f"TRD-{prefix}-{i:06d}" for i in range(1, n + 1)]
    cpty_ids = [f"CPTY-{np.random.randint(1000, 4500)}" for _ in range(n)]
    sectors = np.random.choice(SECTORS, size=n, p=[0.18, 0.16, 0.17, 0.21, 0.14, 0.14])
    desks = np.random.choice(DESKS, size=n)

    ead = np.round(np.random.lognormal(mean=12.2, sigma=0.85, size=n), 2)
    base_pd = np.random.beta(a=1.5, b=45, size=n)
    stress_mask = np.isin(sectors, ["Commercial Real Estate", "Energy"])
    pd_rate = np.where(stress_mask, base_pd + day_shift, base_pd)
    pd_rate = np.round(np.clip(pd_rate, 0.001, 0.45), 4)

    lgd_rate = np.round(np.random.uniform(0.25, 0.65, size=n), 4)
    liq_haircut = np.round(np.random.uniform(0.05, 0.30, size=n), 4)

    fo_df = pd.DataFrame({
        "trade_id": trade_ids,
        "counterparty_id": cpty_ids,
        "sector": sectors,
        "desk": desks,
        "ead_usd": ead,
        "pd_rate": pd_rate,
        "lgd_rate": lgd_rate,
        "liquidity_haircut": liq_haircut,
        "reporting_date": rep_date
    })

    # Inject control breaks into General Ledger extract
    gl_df = fo_df[["trade_id", "counterparty_id", "sector", "ead_usd", "pd_rate", "reporting_date"]].copy()
    gl_df.rename(columns={"ead_usd": "gl_ead_usd", "pd_rate": "gl_pd_rate"}, inplace=True)

    drop_idx = np.random.choice(gl_df.index, size=65, replace=False)
    gl_df = gl_df.drop(drop_idx).reset_index(drop=True)

    mismatch_idx = np.random.choice(gl_df.index, size=90, replace=False)
    gl_df.loc[mismatch_idx, "gl_ead_usd"] = np.round(gl_df.loc[mismatch_idx, "gl_ead_usd"] * 1.08, 2)

    stale_idx = np.random.choice(gl_df.index, size=75, replace=False)
    gl_df.loc[stale_idx, "gl_pd_rate"] = np.round(gl_df.loc[stale_idx, "gl_pd_rate"] * 0.70, 4)

    dup_rows = gl_df.sample(n=30, random_state=7)
    gl_df = pd.concat([gl_df, dup_rows], ignore_index=True)

    return fo_df, gl_df

if __name__ == "__main__":
    fo_d1, gl_d1 = build_daily_book(DATES[0], day_shift=0.0)
    fo_d2, gl_d2 = build_daily_book(DATES[1], day_shift=0.012)

    fo_all = pd.concat([fo_d1, fo_d2], ignore_index=True)
    gl_all = pd.concat([gl_d1, gl_d2], ignore_index=True)

    fo_all.to_sql("front_office_positions", con=engine, if_exists="append", index=False)
    gl_all.to_sql("general_ledger_extract", con=engine, if_exists="append", index=False)

    print(f"Loaded {len(fo_all):,} Front Office rows and {len(gl_all):,} General Ledger rows into MySQL.")