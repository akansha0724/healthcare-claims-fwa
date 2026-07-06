"""
prep.py — Build peer benchmarks and facility-level payment-integrity features
from the SPARCS cost-transparency file.

Core idea (how payment-integrity teams actually screen billing):
a hospital's charge for an APR-DRG at a given severity should look like its
PEERS' charge for the same DRG at the same severity. Systematic deviation —
especially charge-to-COST markup far above peers — is the audit signal.

Feature design:
- Peer group = APR-DRG code x severity code, statewide, groups with >= 10
  facilities (otherwise there is no meaningful peer benchmark).
- markup = mean_charge / mean_cost per facility x DRG x severity row.
- Robust z-score of log(markup) within each peer group (median/MAD — a few
  extreme facilities must not drag the benchmark toward themselves).
- Facility roll-up: discharge-weighted mean markup-z, estimated excess
  charges vs peer-median charge, and a severity-mix (upcoding proxy) index
  computed case-mix-adjusted: facility share of Major/Extreme discharges vs
  the statewide share expected for ITS OWN DRG mix.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent.parent
RAW = ROOT / "data" / "sparcs_2021.csv"

MIN_PEERS = 10          # facilities needed for a valid peer benchmark
MIN_DISCHARGES = 50     # facility volume floor for scoring (tiny = unstable)


def load_rows() -> pd.DataFrame:
    df = pd.read_csv(RAW)
    df = df[(df["mean_cost"] > 0) & (df["mean_charge"] > 0) & (df["discharges"] > 0)]
    df["markup"] = df["mean_charge"] / df["mean_cost"]
    df["log_markup"] = np.log(df["markup"])
    df["severe"] = df["apr_severity_of_illness_code"].isin([3, 4])
    return df


def add_peer_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Peer benchmarks within each DRG x severity group (robust)."""
    g = df.groupby(["apr_drg_code", "apr_severity_of_illness_code"])
    stats = g.agg(
        n_fac=("pfi", "nunique"),
        med_log_markup=("log_markup", "median"),
        med_charge=("mean_charge", "median"),
    )
    mad = g["log_markup"].apply(lambda s: (s - s.median()).abs().median())
    stats["mad_log_markup"] = mad
    df = df.merge(stats, left_on=["apr_drg_code", "apr_severity_of_illness_code"],
                  right_index=True, how="left")
    df = df[df["n_fac"] >= MIN_PEERS].copy()
    # robust z: 1.4826*MAD ~ std under normality; floor MAD to avoid div-by-0
    df["z_markup"] = ((df["log_markup"] - df["med_log_markup"])
                      / (1.4826 * df["mad_log_markup"].clip(lower=0.01)))
    df["excess_charge"] = (df["mean_charge"] - df["med_charge"]) * df["discharges"]
    return df


def facility_features(df: pd.DataFrame) -> pd.DataFrame:
    """One row per facility with the audit-screening features."""
    w = df["discharges"]

    def wavg(col):
        return lambda s: np.average(s, weights=df.loc[s.index, "discharges"])

    fac = df.groupby(["pfi", "facility_name"]).agg(
        discharges=("discharges", "sum"),
        drg_lines=("apr_drg_code", "size"),
        wz_markup=("z_markup", wavg("z_markup")),
        median_markup=("markup", "median"),
        excess_charge_usd=("excess_charge", "sum"),
        pct_lines_extreme_markup=("z_markup", lambda s: (s > 3).mean()),
    ).reset_index()

    # case-mix-adjusted severity index: observed severe share vs the share
    # expected if this facility matched statewide severity rates for its own
    # DRG mix (upcoding screen)
    drg_sev = (df.groupby("apr_drg_code")
                 .apply(lambda d: np.average(d["severe"], weights=d["discharges"]),
                        include_groups=False)
                 .rename("expected_severe"))
    tmp = df.merge(drg_sev, left_on="apr_drg_code", right_index=True)
    fac_sev = tmp.groupby("pfi").apply(
        lambda d: pd.Series({
            "observed_severe": np.average(d["severe"], weights=d["discharges"]),
            "expected_severe": np.average(d["expected_severe"], weights=d["discharges"]),
        }), include_groups=False)
    fac_sev["severity_index"] = fac_sev["observed_severe"] - fac_sev["expected_severe"]
    fac = fac.merge(fac_sev[["severity_index"]], on="pfi")

    fac = fac[fac["discharges"] >= MIN_DISCHARGES].copy()
    return fac
