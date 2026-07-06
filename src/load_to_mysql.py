"""
load_to_mysql.py — Load the SPARCS cost CSV into MySQL `claims_fwa`. Optional:
the Python analysis reads the CSV directly, so no DB is required to reproduce.

Usage: python src/load_to_mysql.py
Env (optional): DB_HOST, DB_PORT, DB_USER, DB_PASSWORD (defaults: root@localhost)
"""

import os
import sys
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).parent.parent
CSV = ROOT / "data" / "sparcs_2021.csv"

COLS = {
    "year": "year", "pfi": "pfi", "facility_name": "facility_name",
    "apr_drg_code": "apr_drg_code", "apr_drg_description": "apr_drg_desc",
    "apr_severity_of_illness_code": "severity_code",
    "apr_severity_of_illness_description": "severity_desc",
    "apr_medical_surgical_description": "med_surg",
    "discharges": "discharges", "mean_charge": "mean_charge",
    "median_charge": "median_charge", "mean_cost": "mean_cost",
    "median_cost": "median_cost",
}


def get_engine():
    user, pwd = os.environ.get("DB_USER", "root"), os.environ.get("DB_PASSWORD", "")
    host, port = os.environ.get("DB_HOST", "localhost"), os.environ.get("DB_PORT", "3306")
    return create_engine(
        f"mysql+pymysql://{quote_plus(user)}:{quote_plus(pwd)}@{host}:{port}"
        f"/claims_fwa?charset=utf8mb4")


def main() -> int:
    df = pd.read_csv(CSV)[list(COLS)].rename(columns=COLS)
    eng = get_engine()
    with eng.begin() as conn:
        conn.execute(text("TRUNCATE TABLE discharges"))
    df.to_sql("discharges", eng, if_exists="append", index=False, chunksize=5000)
    with eng.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM discharges")).scalar()
    print(f"loaded discharges={n:,}")
    return 0 if n == len(df) else 1


if __name__ == "__main__":
    sys.exit(main())
