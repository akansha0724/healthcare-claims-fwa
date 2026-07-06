# Healthcare Claims FWA Analytics — which hospitals should a payer audit first?

**Business question:** across 200+ hospitals and 111,000 billing lines, which providers are billing so far outside their peers that they warrant a medical-record audit — and how many dollars are at stake?

This is the day-job of a payment-integrity team at a health payer (**Optum / OptumInsight**, a Blue plan, or CMS): detect **fraud, waste and abuse** in claims, screen the provider network against the federal exclusion list, and hand investigators a *ranked, dollar-quantified* audit list instead of a hunch. It reuses the exact modelling toolkit from my [credit default risk project](https://github.com/akansha0724/credit-default-risk-analytics) — anomaly detection, ensemble methods, business-cost framing — applied to healthcare claims.

**Stack:** MySQL 8.0 · Python (pandas, scikit-learn, matplotlib) · SPARCS Socrata API · OIG LEIE
**Data (both real, both federal/state open data):**
- **NY SPARCS Cost Transparency 2021** — 111,155 rows, one per hospital × APR-DRG × severity, with discharge counts and mean/median charge *and cost* (204 facilities).
- **OIG LEIE** — 83,464 currently-excluded providers (the list every payer screens against).

## Two controls, because real FWA programs run both

### 1. Billing-outlier detection → a ranked audit list
The screen a payment-integrity analyst actually uses: a hospital's **charge-to-cost markup** for a given APR-DRG at a given severity should look like its *peers'* for the same DRG and severity. Systematic deviation is the audit signal.

- **Peer benchmark** = DRG × severity group (statewide, ≥10 facilities), with a **robust z-score** (median/MAD, so a few extreme facilities can't drag the benchmark toward themselves).
- **Case-mix-adjusted severity index** — an upcoding proxy: a facility's Major/Extreme share vs. what its *own DRG mix* would predict statewide.
- **Two independent detectors** — a transparent peer-markup rule *and* an unsupervised **Isolation Forest** over the full feature vector. Facilities flagged by **both** are the priority set (agreement cuts false positives).

**Result:** of 200 scored facilities, **6 are flagged by both detectors** as Priority-1 audit candidates. The full ranked list with estimated excess charges is in [reports/audit_list.csv](reports/audit_list.csv).

### 2. Provider exclusion screening (OIG LEIE)
The second standard control: no provider on the OIG exclusion list may be paid by a federal program, so payers screen their network monthly. This profiles the 83,464-provider list (**39% excluded for fraud-class offenses**) and implements `screen_roster()` — the exact-NPI check itself. It also states the honest limitation: only ~8,700 exclusions carry an NPI, so production screening needs name+DOB fuzzy matching too.

## Results

### The audit landscape — where markup and anomaly agree
![Audit landscape scatter: peer-relative markup vs severity-mix index, Isolation Forest flags in coral](reports/figures/audit_landscape.png)

<table>
<tr>
<td width="50%"><img src="reports/figures/markup_distribution.png" alt="Distribution of charge-to-cost markup across NY hospitals"></td>
<td width="50%"><img src="reports/figures/top_excess_charges.png" alt="Top 15 facilities by estimated excess charges"></td>
</tr>
</table>

![OIG LEIE exclusion grounds](reports/figures/leie_exclusion_grounds.png)

**Recommendation:** route the Priority-1 set to medical-record audit (peer-markup **and** multivariate anomaly agree); desk-review Priority-2. The excess-charge estimate quantifies audit ROI — even a 10–20% substantiation rate on the flagged excess is a material recovery.

## Honest notes (read before quoting numbers)
- **This flags billing *outliers*, not proven fraud.** High markup can reflect legitimate case complexity, teaching-hospital cost structure, or charge-master policy. That's exactly why the output is an *audit queue* (a lead list for human investigators), not an accusation — which is how real FWA programs work.
- **"Excess charges" are charge-vs-peer-median estimates**, not confirmed overpayments; charges ≠ payments. The number sizes audit priority, it isn't a recovery figure.
- Peer groups need ≥10 facilities and facilities need ≥50 discharges to be scored — thin groups have no meaningful benchmark.
- SPARCS is a NY all-payer dataset (a strong public proxy); a real Optum engagement runs the identical method on its own multi-state Medicare Advantage claims.

## Repo layout
```
data/     sparcs_2021.csv (111K rows) · leie_exclusions.csv (83K providers)
sql/      01_schema.sql · 02_analysis_queries.sql (peer-benchmark queries, window functions)
src/      download_data.py · prep.py (peer benchmarks + features) · load_to_mysql.py
          fwa_analysis.py (two detectors + audit list) · leie_screening.py
reports/  audit_list.csv · fwa_results.md · leie_summary.md · sql_results.txt · figures/*.png
```

## Reproduce
```bash
pip install -r requirements.txt
python src/download_data.py        # pull the SPARCS year from the Socrata API

# SQL layer (optional — needs MySQL 8):
mysql -u root -p < sql/01_schema.sql
python src/load_to_mysql.py
mysql -u root -p -t claims_fwa < sql/02_analysis_queries.sql

# Python analysis (no DB needed):
python src/fwa_analysis.py         # ranked audit list + figures
python src/leie_screening.py       # exclusion-list profile + screen_roster()
```

## Data sources
NY SPARCS Cost Transparency ([health.data.ny.gov, dataset 7dtz-qxmr](https://health.data.ny.gov/Health/Hospital-Inpatient-Discharges-SPARCS-De-Identified/7dtz-qxmr)) · OIG List of Excluded Individuals/Entities ([oig.hhs.gov/exclusions](https://oig.hhs.gov/exclusions/exclusions_list.asp)).
