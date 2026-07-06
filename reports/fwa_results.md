# FWA billing-integrity results — NY SPARCS 2021

- Peer-benchmarked lines: **110,713** (DRG x severity groups with >= 10 facilities)
- Facilities scored: **200** (>= 50 discharges)
- Statewide median charge-to-cost markup: **3.15x**

## Detector 1 — peer-relative markup screen
- Flagged (top decile by weighted markup-z): **20 facilities**
- Their combined **excess charges vs peer-median: $19,314M** across 343,306 discharges

## Detector 2 — Isolation Forest (multivariate)
- Flagged: **20 facilities** (10% contamination)
- **Flagged by BOTH detectors: 6** — the priority audit set

## Priority-1 audit candidates (both detectors, ranked by excess $)

| Facility | Discharges | Median markup | Excess charges |
|---|---|---|---|
| Westchester Medical Center | 22,566 | 5.63x | $3,479.2M |
| Mount Sinai South Nassau | 20,719 | 6.86x | $929.2M |
| Mount Sinai Brooklyn | 7,454 | 6.46x | $445.0M |
| Long Island Community Hospital | 7,955 | 5.76x | $205.2M |
| HealthAlliance Hospital Broadway Campus | 5,602 | 7.06x | $189.4M |
| St Anthony Community Hospital | 1,991 | 6.26x | $69.2M |

**Recommendation:** route the P1 set to medical-record audit (markup AND multivariate anomaly agree); desk-review P2. The excess-charge dollars quantify audit ROI — recovery even at a 10-20% substantiation rate is material.