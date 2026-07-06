# LEIE exclusion screening — profile

- Currently excluded providers nationwide: **83,464**
- In New York: **4,413**
- With a real NPI on file (exact-match screenable): **8,684** — the other 74,780 predate NPIs or lack one, which is why real-world screening also needs name+DOB fuzzy matching
- Excluded for fraud-class offenses: **32,399** (39%)

Top exclusion grounds:

- License revocation/surrender: 33,243
- Program-related conviction: 25,828
- Patient abuse/neglect conviction: 8,079
- Felony healthcare fraud: 5,836
- Other: 4,010
- Felony controlled substance: 3,566

`screen_roster(roster, leie)` performs the exact-NPI screen a payer runs monthly — any hit is an immediate payment stop and lookback.