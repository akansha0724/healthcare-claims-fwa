-- =============================================================================
-- Healthcare Claims FWA — billing-integrity query set
-- The peer-benchmarking a payment-integrity analyst does before modelling.
-- Run: mysql claims_fwa < sql/02_analysis_queries.sql
-- =============================================================================
USE claims_fwa;

-- Q1. Statewide charge-to-cost markup (the base rate)
SELECT ROUND(SUM(mean_charge * discharges) / SUM(mean_cost * discharges), 2) AS wtd_markup,
       COUNT(*) AS n_lines, COUNT(DISTINCT pfi) AS facilities
FROM discharges
WHERE mean_cost > 0 AND discharges > 0;

-- Q2. Markup by facility (discharge-weighted), most aggressive first
SELECT pfi, facility_name,
       SUM(discharges) AS discharges,
       ROUND(SUM(mean_charge * discharges) / SUM(mean_cost * discharges), 2) AS wtd_markup
FROM discharges
WHERE mean_cost > 0 AND discharges > 0
GROUP BY pfi, facility_name
HAVING discharges >= 50
ORDER BY wtd_markup DESC
LIMIT 15;

-- Q3. Peer benchmark: median markup per DRG x severity, and how many facilities
--     bill it (only groups with a real peer set are usable for outlier flags)
WITH line_markup AS (
    SELECT apr_drg_code, severity_code, pfi,
           mean_charge / mean_cost AS markup
    FROM discharges WHERE mean_cost > 0 AND discharges > 0
)
SELECT apr_drg_code, severity_code,
       COUNT(DISTINCT pfi) AS peer_facilities,
       ROUND(AVG(markup), 2) AS avg_markup
FROM line_markup
GROUP BY apr_drg_code, severity_code
HAVING peer_facilities >= 10
ORDER BY avg_markup DESC
LIMIT 15;

-- Q4. Facility lines billed far above their DRG x severity peer average
--     (window function: peer mean computed inline, then compared)
WITH scored AS (
    SELECT pfi, facility_name, apr_drg_code, severity_code, discharges,
           mean_charge,
           AVG(mean_charge) OVER (PARTITION BY apr_drg_code, severity_code) AS peer_avg_charge,
           COUNT(*)         OVER (PARTITION BY apr_drg_code, severity_code) AS peer_n
    FROM discharges
    WHERE mean_cost > 0 AND discharges > 0
)
SELECT pfi, facility_name,
       COUNT(*) AS lines_2x_peer,
       ROUND(SUM((mean_charge - peer_avg_charge) * discharges) / 1e6, 1) AS excess_charge_m
FROM scored
WHERE peer_n >= 10 AND mean_charge > 2 * peer_avg_charge
GROUP BY pfi, facility_name
ORDER BY excess_charge_m DESC
LIMIT 15;

-- Q5. Severity mix by facility (upcoding screen): share of Major/Extreme cases
SELECT pfi, facility_name,
       SUM(discharges) AS discharges,
       ROUND(100 * SUM(CASE WHEN severity_code IN (3,4) THEN discharges ELSE 0 END)
                 / SUM(discharges), 1) AS pct_severe
FROM discharges
WHERE discharges > 0
GROUP BY pfi, facility_name
HAVING discharges >= 500
ORDER BY pct_severe DESC
LIMIT 15;
