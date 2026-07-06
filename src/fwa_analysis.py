"""
fwa_analysis.py — Billing-outlier detection: rank facilities for audit.

Two independent detectors, then a combined audit list:
1. Peer-relative markup screen — discharge-weighted robust z of charge-to-cost
   markup vs DRG x severity peers (transparent, defensible to a facility).
2. Isolation Forest — unsupervised anomaly detection over the full facility
   feature vector (catches multivariate weirdness single rules miss).

Output: reports/audit_list.csv (ranked), figures, reports/fwa_results.md.
"""

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

sys.path.insert(0, str(Path(__file__).parent))
from prep import load_rows, add_peer_stats, facility_features, ROOT  # noqa: E402

FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
TEAL, CORAL = "#2a9d8f", "#e76f51"


def main():
    rows = add_peer_stats(load_rows())
    fac = facility_features(rows)

    out = ["# FWA billing-integrity results — NY SPARCS 2021", ""]
    out.append(f"- Peer-benchmarked lines: **{len(rows):,}** (DRG x severity groups with >= 10 facilities)")
    out.append(f"- Facilities scored: **{len(fac)}** (>= 50 discharges)")
    out.append(f"- Statewide median charge-to-cost markup: **{rows['markup'].median():.2f}x**")
    out.append("")

    # ── detector 1: peer-relative markup ─────────────────────────────────────
    fac = fac.sort_values("wz_markup", ascending=False)
    top10pct = fac.head(max(1, len(fac) // 10))
    out.append("## Detector 1 — peer-relative markup screen")
    out.append(f"- Flagged (top decile by weighted markup-z): **{len(top10pct)} facilities**")
    out.append(f"- Their combined **excess charges vs peer-median: "
               f"${top10pct['excess_charge_usd'].sum()/1e6:,.0f}M** across "
               f"{top10pct['discharges'].sum():,.0f} discharges")
    out.append("")

    # ── detector 2: isolation forest ─────────────────────────────────────────
    feats = ["wz_markup", "median_markup", "pct_lines_extreme_markup",
             "severity_index", "discharges"]
    X = fac[feats].copy()
    X["discharges"] = np.log1p(X["discharges"])
    iso = IsolationForest(n_estimators=400, contamination=0.10, random_state=42)
    fac["iso_score"] = -iso.fit(X).score_samples(X)   # higher = more anomalous
    fac["iso_flag"] = iso.predict(X) == -1

    both = fac[(fac["iso_flag"]) & (fac["wz_markup"] > fac["wz_markup"].quantile(0.9))]
    out.append("## Detector 2 — Isolation Forest (multivariate)")
    out.append(f"- Flagged: **{int(fac['iso_flag'].sum())} facilities** (10% contamination)")
    out.append(f"- **Flagged by BOTH detectors: {len(both)}** — the priority audit set")
    out.append("")

    # ── audit list ────────────────────────────────────────────────────────────
    audit = fac.copy()
    audit["priority"] = np.where(
        audit.index.isin(both.index), "P1 - both detectors",
        np.where(audit["iso_flag"] | (audit["wz_markup"] > audit["wz_markup"].quantile(0.9)),
                 "P2 - one detector", "clear"))
    cols = ["pfi", "facility_name", "discharges", "median_markup", "wz_markup",
            "severity_index", "excess_charge_usd", "iso_score", "priority"]
    audit = audit.sort_values(["priority", "excess_charge_usd"],
                              ascending=[True, False])[cols].round(3)
    audit.to_csv(ROOT / "reports" / "audit_list.csv", index=False)

    p1 = audit[audit["priority"] == "P1 - both detectors"]
    out.append("## Priority-1 audit candidates (both detectors, ranked by excess $)")
    out.append("")
    out.append("| Facility | Discharges | Median markup | Excess charges |")
    out.append("|---|---|---|---|")
    for _, r in p1.head(8).iterrows():
        out.append(f"| {r['facility_name'][:48]} | {r['discharges']:,.0f} | "
                   f"{r['median_markup']:.2f}x | ${r['excess_charge_usd']/1e6:,.1f}M |")
    out.append("")

    # ── figures ───────────────────────────────────────────────────────────────
    plt.figure(figsize=(9, 5))
    plt.hist(fac["median_markup"], bins=50, color=TEAL)
    plt.axvline(rows["markup"].median(), color=CORAL, ls="--",
                label=f"statewide median {rows['markup'].median():.2f}x")
    plt.xlabel("Facility median charge-to-cost markup")
    plt.ylabel("Facilities")
    plt.title("Charge-to-cost markup across 200+ NY hospitals")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIG / "markup_distribution.png", dpi=150)
    plt.close()

    top = fac.nlargest(15, "excess_charge_usd")
    plt.figure(figsize=(10, 6))
    plt.barh(top["facility_name"].str[:42][::-1],
             (top["excess_charge_usd"] / 1e6)[::-1], color=CORAL)
    plt.xlabel("Excess charges vs peer-median ($M)")
    plt.title("Top 15 facilities by estimated excess charges (2021)")
    plt.tight_layout()
    plt.savefig(FIG / "top_excess_charges.png", dpi=150)
    plt.close()

    plt.figure(figsize=(9, 6))
    sc = plt.scatter(fac["wz_markup"], fac["severity_index"],
                     s=np.sqrt(fac["discharges"]) / 3,
                     c=np.where(fac["iso_flag"], CORAL, TEAL), alpha=.65)
    plt.axvline(fac["wz_markup"].quantile(.9), color="grey", ls=":")
    plt.axhline(0, color="grey", lw=.6)
    plt.xlabel("Peer-relative markup (weighted z)")
    plt.ylabel("Severity-mix index (upcoding proxy)")
    plt.title("Audit landscape — size = volume, coral = Isolation Forest flag")
    plt.tight_layout()
    plt.savefig(FIG / "audit_landscape.png", dpi=150)
    plt.close()

    out.append("**Recommendation:** route the P1 set to medical-record audit "
               "(markup AND multivariate anomaly agree); desk-review P2. The "
               "excess-charge dollars quantify audit ROI — recovery even at a "
               "10-20% substantiation rate is material.")

    text = "\n".join(out)
    (ROOT / "reports" / "fwa_results.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
