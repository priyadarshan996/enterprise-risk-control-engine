CREATE DATABASE IF NOT EXISTS enterprise_risk_control_db;
USE enterprise_risk_control_db;

DROP TABLE IF EXISTS exception_audit_log;
DROP TABLE IF EXISTS risk_thresholds;
DROP TABLE IF EXISTS general_ledger_extract;
DROP TABLE IF EXISTS front_office_positions;

-- Source 1: Trading/Loan Desk records
CREATE TABLE front_office_positions (
    trade_id VARCHAR(20) PRIMARY KEY,
    counterparty_id VARCHAR(15) NOT NULL,
    sector VARCHAR(30) NOT NULL,
    desk VARCHAR(30) NOT NULL,
    ead_usd DECIMAL(15, 2) NOT NULL,
    pd_rate DECIMAL(6, 4) NOT NULL,
    lgd_rate DECIMAL(6, 4) NOT NULL,
    liquidity_haircut DECIMAL(5, 4) NOT NULL,
    reporting_date DATE NOT NULL
);

-- Source 2: Accounting/Finance General Ledger extract
CREATE TABLE general_ledger_extract (
    gl_entry_id INT AUTO_INCREMENT PRIMARY KEY,
    trade_id VARCHAR(20) NOT NULL,
    counterparty_id VARCHAR(15) NOT NULL,
    sector VARCHAR(30) NOT NULL,
    gl_ead_usd DECIMAL(15, 2) NOT NULL,
    gl_pd_rate DECIMAL(6, 4) NOT NULL,
    reporting_date DATE NOT NULL
);

-- Governance: Risk Appetite Limits
CREATE TABLE risk_thresholds (
    metric_name VARCHAR(50) PRIMARY KEY,
    amber_limit DECIMAL(10, 4) NOT NULL,
    red_breach_limit DECIMAL(10, 4) NOT NULL,
    escalation_owner VARCHAR(50) NOT NULL
);

INSERT INTO risk_thresholds VALUES
('SECTOR_CONCENTRATION_PCT', 0.1800, 0.2200, 'Credit Risk Coverage'),
('PORTFOLIO_AVG_PD', 0.0350, 0.0450, 'Portfolio Risk Management'),
('STRESSED_EL_RATIO', 0.0300, 0.0400, 'CCAR Risk Controllers');

-- Governance: Automated Reconciliation & Limit Exception Log
CREATE TABLE exception_audit_log (
    exception_id INT AUTO_INCREMENT PRIMARY KEY,
    run_date DATE NOT NULL,
    trade_id VARCHAR(20),
    break_category VARCHAR(40) NOT NULL,
    variance_usd DECIMAL(15, 2) DEFAULT 0.00,
    sla_severity VARCHAR(15) NOT NULL,
    escalation_team VARCHAR(40) NOT NULL,
    status VARCHAR(20) DEFAULT 'OPEN'
);