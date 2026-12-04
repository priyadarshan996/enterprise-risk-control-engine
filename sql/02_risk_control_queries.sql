USE enterprise_risk_control_db;

-- 1. SQL Reconciliation: Find Missing Trades & Exposure Mismatches directly in SQL
SELECT 
    fo.reporting_date,
    fo.trade_id,
    fo.sector,
    fo.ead_usd AS front_office_ead,
    gl.gl_ead_usd AS general_ledger_ead,
    ROUND(COALESCE(gl.gl_ead_usd, 0) - fo.ead_usd, 2) AS variance_usd,
    CASE 
        WHEN gl.trade_id IS NULL THEN 'Missing in GL'
        WHEN ABS(gl.gl_ead_usd - fo.ead_usd) / fo.ead_usd > 0.01 THEN 'Amount Mismatch'
        ELSE 'Matched'
    END AS recon_status
FROM front_office_positions fo
LEFT JOIN (
    SELECT DISTINCT trade_id, gl_ead_usd, reporting_date 
    FROM general_ledger_extract
) gl ON fo.trade_id = gl.trade_id AND fo.reporting_date = gl.reporting_date
WHERE gl.trade_id IS NULL 
   OR ABS(gl.gl_ead_usd - fo.ead_usd) / fo.ead_usd > 0.01;


-- 2. Sector Concentration & Risk Appetite Limit Breach Check (CTE + CASE)
WITH sector_exposure AS (
    SELECT 
        reporting_date,
        sector,
        COUNT(trade_id) AS total_trades,
        SUM(ead_usd) AS sector_ead,
        SUM(baseline_el) AS sector_baseline_el,
        SUM(stressed_el) AS sector_stressed_el
    FROM risk_analytics_mart
    WHERE reporting_date = '2026-12-03'
    GROUP BY reporting_date, sector
)
SELECT 
    sector,
    total_trades,
    ROUND(sector_ead, 2) AS sector_ead_usd,
    ROUND(sector_ead * 100.0 / SUM(sector_ead) OVER (), 2) AS concentration_pct,
    ROUND(sector_baseline_el, 2) AS baseline_el_usd,
    ROUND(sector_stressed_el, 2) AS stressed_el_usd,
    CASE 
        WHEN (sector_ead / SUM(sector_ead) OVER ()) > 0.22 THEN 'RED BREACH'
        WHEN (sector_ead / SUM(sector_ead) OVER ()) > 0.18 THEN 'AMBER ALERT'
        ELSE 'WITHIN LIMIT'
    END AS limit_status
FROM sector_exposure
ORDER BY concentration_pct DESC;


-- 3. Day-over-Day (DoD) Expected Loss Variance by Sector (Window Function LAG)
WITH daily_sector_risk AS (
    SELECT 
        sector,
        reporting_date,
        SUM(ead_usd) AS total_ead,
        SUM(baseline_el) AS total_el
    FROM risk_analytics_mart
    GROUP BY sector, reporting_date
)
SELECT 
    sector,
    reporting_date,
    ROUND(total_el, 2) AS current_day_el,
    ROUND(LAG(total_el) OVER (PARTITION BY sector ORDER BY reporting_date), 2) AS prev_day_el,
    ROUND(total_el - LAG(total_el) OVER (PARTITION BY sector ORDER BY reporting_date), 2) AS dod_el_change
FROM daily_sector_risk
ORDER BY sector, reporting_date;


-- 4. Top 3 Highest-Risk Counterparties per Sector (DENSE_RANK)
WITH cpty_risk AS (
    SELECT 
        sector,
        counterparty_id,
        SUM(ead_usd) AS total_exposure,
        SUM(stressed_el) AS total_stressed_el,
        DENSE_RANK() OVER (PARTITION BY sector ORDER BY SUM(stressed_el) DESC) AS risk_rank
    FROM risk_analytics_mart
    WHERE reporting_date = '2026-12-03'
    GROUP BY sector, counterparty_id
)
SELECT * 
FROM cpty_risk
WHERE risk_rank <= 3;


-- 5. SLA Governance Summary: Open Exceptions by Team & Severity
SELECT 
    escalation_team,
    sla_severity,
    COUNT(*) AS open_exceptions,
    ROUND(SUM(variance_usd), 2) AS total_variance_usd
FROM exception_audit_log
GROUP BY escalation_team, sla_severity
ORDER BY FIELD(sla_severity, 'Critical', 'High', 'Medium'), open_exceptions DESC;