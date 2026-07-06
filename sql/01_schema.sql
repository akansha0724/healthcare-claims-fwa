-- =============================================================================
-- Healthcare Claims FWA — MySQL schema
-- Source: NY SPARCS Inpatient Discharges (De-Identified) Cost Transparency, 2021
-- Grain: one row per facility x APR-DRG x severity
-- =============================================================================

CREATE DATABASE IF NOT EXISTS claims_fwa
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE claims_fwa;

CREATE TABLE IF NOT EXISTS discharges (
    row_id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    year            SMALLINT,
    pfi             INT           COMMENT 'Permanent Facility Identifier',
    facility_name   VARCHAR(150),
    apr_drg_code    SMALLINT      COMMENT 'All-Patient-Refined DRG',
    apr_drg_desc    VARCHAR(200),
    severity_code   TINYINT       COMMENT '1=Minor .. 4=Extreme',
    severity_desc   VARCHAR(30),
    med_surg        VARCHAR(20),
    discharges      INT,
    mean_charge     DECIMAL(14,2),
    median_charge   DECIMAL(14,2),
    mean_cost       DECIMAL(14,2),
    median_cost     DECIMAL(14,2),
    PRIMARY KEY (row_id),
    KEY ix_fac (pfi),
    KEY ix_drg_sev (apr_drg_code, severity_code)
) ENGINE=InnoDB;
