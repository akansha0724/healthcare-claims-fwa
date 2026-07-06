"""
download_data.py — Pull the latest SPARCS "Cost Transparency" year from the
NY State Health Data Socrata API (no key required) into data/sparcs_2021.csv.

Dataset: Hospital Inpatient Discharges (SPARCS De-Identified): Cost
Transparency — one row per facility x APR-DRG x severity, with discharge
counts and mean/median charge and cost. ~111K rows for 2021.

API: https://health.data.ny.gov/resource/7dtz-qxmr
"""

import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "sparcs_2021.csv"
BASE = "https://health.data.ny.gov/resource/7dtz-qxmr.csv"
YEAR = "2021"
PAGE = 50000

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def fetch(offset: int) -> pd.DataFrame:
    url = (f"{BASE}?$where=year='{YEAR}'&$order=pfi,apr_drg_code,"
           f"apr_severity_of_illness_code&$limit={PAGE}&$offset={offset}")
    req = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return pd.read_csv(io.BytesIO(r.read()))


def main() -> int:
    pages = []
    offset = 0
    while True:
        df = fetch(offset)
        if df.empty:
            break
        pages.append(df)
        print(f"  page @{offset}: {len(df):,} rows")
        if len(df) < PAGE:
            break
        offset += PAGE
    full = pd.concat(pages, ignore_index=True)
    full.to_csv(OUT, index=False)
    print(f"wrote {OUT.name}: {len(full):,} rows, "
          f"{OUT.stat().st_size/1e6:.1f} MB, {full['facility_name'].nunique()} facilities")
    return 0


if __name__ == "__main__":
    sys.exit(main())
