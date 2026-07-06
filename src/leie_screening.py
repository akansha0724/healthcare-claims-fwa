"""
leie_screening.py — Provider exclusion screening against the OIG LEIE.

The second standard FWA control: any provider on the OIG List of Excluded
Individuals/Entities must not be paid by a federal program — payers screen
their networks against it monthly. This module profiles the list and provides
the screening function itself.

Writes reports/leie_summary.md + one figure.
"""

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).parent.parent
FIG = ROOT / "reports" / "figures"

# the exclusion types that matter most (program-related convictions)
EXCL_LABELS = {
    "1128a1": "Program-related conviction",
    "1128a2": "Patient abuse/neglect conviction",
    "1128a3": "Felony healthcare fraud",
    "1128a4": "Felony controlled substance",
    "1128b4": "License revocation/surrender",
    "1128b7": "Fraud/kickbacks (civil)",
    "1128b14": "Default on health-ed loan",
}


def load_leie() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "leie_exclusions.csv", dtype=str)
    df["excl_year"] = pd.to_numeric(df["EXCLDATE"].str[:4], errors="coerce")
    df["excl_label"] = df["EXCLTYPE"].map(EXCL_LABELS).fillna("Other")
    return df


def _has_real_npi(leie: pd.DataFrame) -> pd.Series:
    # LEIE stores "no NPI" as the literal string 0000000000
    return pd.to_numeric(leie["NPI"], errors="coerce").fillna(0) > 0


def screen_roster(roster: pd.DataFrame, leie: pd.DataFrame) -> pd.DataFrame:
    """Exact-NPI screening: the check a payer runs on its network every month.
    roster needs an 'npi' column; returns matched exclusions."""
    have_npi = leie[_has_real_npi(leie)]
    return roster.merge(have_npi, left_on="npi", right_on="NPI", how="inner")


def main():
    leie = load_leie()
    ny = leie[leie["STATE"] == "NY"]

    out = ["# LEIE exclusion screening — profile", ""]
    out.append(f"- Currently excluded providers nationwide: **{len(leie):,}**")
    out.append(f"- In New York: **{len(ny):,}**")
    out.append(f"- With a real NPI on file (exact-match screenable): "
               f"**{int(_has_real_npi(leie).sum()):,}** — the other "
               f"{int((~_has_real_npi(leie)).sum()):,} predate NPIs or lack one, "
               f"which is why real-world screening also needs name+DOB fuzzy matching")
    fraud = leie["EXCLTYPE"].isin(["1128a1", "1128a3", "1128b7"]).sum()
    out.append(f"- Excluded for fraud-class offenses: **{fraud:,}** "
               f"({fraud/len(leie)*100:.0f}%)")
    out.append("")
    out.append("Top exclusion grounds:")
    out.append("")
    for label, n in leie["excl_label"].value_counts().head(6).items():
        out.append(f"- {label}: {n:,}")
    out.append("")
    out.append("`screen_roster(roster, leie)` performs the exact-NPI screen a payer "
               "runs monthly — any hit is an immediate payment stop and lookback.")

    counts = leie["excl_label"].value_counts().head(7)
    plt.figure(figsize=(9, 5))
    plt.barh(counts.index[::-1], counts.values[::-1], color="#2a9d8f")
    plt.xlabel("Excluded providers")
    plt.title("OIG LEIE — why providers get excluded")
    plt.tight_layout()
    plt.savefig(FIG / "leie_exclusion_grounds.png", dpi=150)
    plt.close()

    text = "\n".join(out)
    (ROOT / "reports" / "leie_summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
