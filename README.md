# Enterprise Risk Control & CCAR Stress Testing Engine

![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=flat&logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat&logo=mysql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Desktop-F2C811?style=flat&logo=powerbi&logoColor=black)
![Domain](https://img.shields.io/badge/Domain-Credit%20Risk%20%26%20Regulatory%20Controls-0F2537?style=flat)

An end-to-end institutional risk governance, sub-ledger reconciliation, and **CCAR (Comprehensive Capital Analysis and Review)** stress-testing pipeline. Built to simulate how tier-1 investment banks validate Front Office trade books against the General Ledger, detect control exceptions under SLA governance, and quantify portfolio Expected Credit Loss (EL) under severely adverse macroeconomic shocks.

---

## Executive Dashboard Preview

![Enterprise Risk Control & CCAR Stress Monitor](assets/dashboard_preview.png)

---

## Business Problem & Architecture

In wholesale banking, regulatory capital reporting (Basel III / CCAR) fails if underlying Front Office (FO) trade data diverges from the General Ledger (GL) or if sector concentration limits breach risk appetite thresholds. This engine automates three core Risk & Control functions:

1. **Automated FO-to-GL Reconciliation:** Cross-validates **40,000 Front Office trades** against **39,930 General Ledger postings** ($11.39bn total exposure) to isolate missing bookings, notional mismatches, duplicate entries, and stale PD ratings.
2. **CCAR Stress Engine & Expected Credit Loss (EL):** Computes baseline and severely adverse stressed losses using $EL = PD \times LGD \times EAD$, applying sector-specific downturn multipliers.
3. **Risk Appetite & SLA Governance:** Enforces portfolio concentration limits (**18% Amber Warning / 22% Red Breach**) and assigns severity-based SLA resolution tiers to open control breaks.

### Data & Analytics Pipeline

```text
┌───────────────────────────┐     ┌──────────────────────────────────┐     ┌─────────────────────────────┐
│   MySQL Operational DB    │     │   Python Risk & Control Engine   │     │   Executive BI & Governance │
│                           │     │                                  │     │                             │
│ • 01_schema.sql           │────▶│ • 01_generate_data.py            │────▶│ • 02_risk_control_queries   │
│   (FO, GL, Audit, Limits) │     │   (40K Trades / $11.39bn Book)   │     │ • 03_generate_control_pack  │
│                           │     │ • 02_reconcile_and_stress.py     │     │ • Power BI CCAR Monitor     │
│                           │     │   (Break Detection & CCAR EL)    │     │   (DAX Measures & Audit Log)│
└───────────────────────────┘     └──────────────────────────────────┘     └─────────────────────────────┘
```

---

## Key Portfolio & Control Insights

| Metric / Control Dimension | Result | Risk Governance Interpretation |
| :--- | :--- | :--- |
| **Total Portfolio Exposure (EAD)** | **$11.39bn** | Multi-sector corporate lending & derivatives book across 6 industry verticals. |
| **Baseline Expected Credit Loss** | **$177.15M** | 1.56% baseline portfolio loss rate under normal macroeconomic conditions. |
| **CCAR Stressed Expected Loss** | **$303.87M** | **+71.5% ($126.72M) surge** in expected loss under severely adverse stress shocks. |
| **Top Concentration & Stress Sector** | **Commercial Real Estate (21.5%)** | Breaches the **18.0% Amber Limit**; stressed EL jumps to **~$79M** under downturn assumptions. |
| **Open Control Breaks** | **483 Exceptions ($53.14M Variance)** | Flagged across 4 categories: *Amount Mismatch* (37.3%), *Missing in GL* (26.9%), *Stale PD Rating* (23.4%), and *Duplicate GL Booking* (12.4%). |

---

## Repository Structure

```text
enterprise-risk-control-engine/
├── sql/
│   ├── 01_schema.sql                   # Normalized relational schema (FO trades, GL postings, audit log, thresholds)
│   └── 02_risk_control_queries.sql     # Views & queries for CCAR sector aggregation, limit breaches, and SLA ageing
├── src/
│   ├── 01_generate_data.py             # Synthetic institutional trade generator (40,000 FO vs. 39,930 GL records)
│   ├── 02_reconcile_and_stress.py      # Sub-ledger reconciliation engine, exception logger & CCAR EL calculator
│   └── 03_generate_control_pack.py     # Automated Excel governance pack & data mart export script
├── output/
│   ├── Daily_Risk_Control_Pack.xlsx    # Automated daily executive risk & control workbook
│   ├── exception_audit_log.csv         # Reconciled control breaks export
│   ├── risk_analytics_mart.csv         # Sector-level baseline & CCAR stressed EL mart
│   └── risk_thresholds.csv             # Risk appetite limits configuration
├── assets/
│   └── dashboard_preview.png           # High-resolution Power BI dashboard export
└── README.md
```

---

## Technical Highlights

### 1. Relational Schema & Analytical SQL (`MySQL`)
* Designed indexed tables (`front_office_trades`, `general_ledger_postings`, `exception_audit_log`, `risk_thresholds`, `risk_analytics_mart`) with foreign-key integrity and audit timestamps.
* Built analytical SQL queries in `sql/02_risk_control_queries.sql` using `CTE`s, `WINDOW` functions, and `CASE` expressions to dynamically classify sector exposures against `18%` Amber and `22%` Red risk appetite thresholds.

### 2. Python Reconciliation, Stress Testing & Control Pack (`Pandas` / `NumPy` / `SQLAlchemy`)
* Performed outer-join trade reconciliation between Front Office and General Ledger books to capture both missing GL records (`70` unbooked trades) and multi-criteria valuation/attribute breaks (`483` total open exceptions).
* Modeled CCAR macroeconomic stress scenarios by shocking baseline Probability of Default ($PD_{stressed}$) and Loss Given Default ($LGD_{stressed}$) across cyclical sectors (Commercial Real Estate, Energy, Technology).
* Automated multi-sheet executive reporting (`Daily_Risk_Control_Pack.xlsx`) via `src/03_generate_control_pack.py`.

### 3. Power BI & DAX Modeling
* Engineered dynamic DAX measures (`Total Exposure`, `Baseline EL`, `CCAR Stressed EL`, `Sector Share %`, `Open Control Breaks`) with institutional financial formatting.
* Integrated dynamic reference threshold lines (`18% Amber Limit`), cross-filtering donut breakdowns, and a drillable reconciliation exception audit table.

---

## How to Reproduce

1. **Clone the Repository**
   ```bash
   git clone [https://github.com/priyadarshan996/enterprise-risk-control-engine.git](https://github.com/priyadarshan996/enterprise-risk-control-engine.git)
   cd enterprise-risk-control-engine
   ```
2. **Initialize MySQL Database**
   * Execute `sql/01_schema.sql` in MySQL Workbench to create `enterprise_risk_control_db`.
3. **Run Data Generation, Reconciliation & Reporting Pipeline**
   ```bash
   pip install pandas numpy sqlalchemy mysql-connector-python openpyxl
   python src/01_generate_data.py
   python src/02_reconcile_and_stress.py
   python src/03_generate_control_pack.py
   ```
4. **Explore Analytics & Dashboard**
   * Run `sql/02_risk_control_queries.sql` for ad-hoc risk views or open `enterprise_risk_ccar_monitor.pbix` in Power BI Desktop and click **Refresh**.

---

## Author

**Priyadarshan Sharma**  
GitHub: [@priyadarshan996](https://github.com/priyadarshan996)