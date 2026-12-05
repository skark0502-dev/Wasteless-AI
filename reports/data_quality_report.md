# Prototype data quality audit

## Coverage and integrity

| Check | Result |
|---|---|
| Raw records in prior archive | 3,304, with 16 exact duplicates |
| Clean records | 3,288, spanning 1,096 dates and three meal types per date |
| Coverage | 1 January 2023 to 31 December 2025 |
| Keys and order | No duplicate date/meal keys. Dates in nondecreasing order |
| Data types | ISO date and text categories, integer counts, 0/1 flags and floating point temperature |
| Missing cleaned cells | Zero. Raw weather had 49 missing values and temperature had 32 |
| Historical feature gaps | 21 missing legacy same-weekday averages. Three missing legacy same-meal averages and three missing prior attendance values |
| Arithmetic and basic validity | Zero negative quantities, served-above-prepared, demand balance or surplus balance violations in cleaned data |
| Extreme cases | Demand ranged from 112 to 9,226. Maximum surplus was 8,153 on 15 December 2024 Lunch. Turnaways reached 5,918 |
| Supplied output alignment | The shared columns of both data tables match. All 495 supplied test outcome keys and demands match the reproduced test outcomes |
| Provenance | Source origin and dataset license remain unverified. Prototype data only |

The original cleaning code uses `Unknown` for missing weather and an earlier same-meal median for missing temperature, with a 28°C fallback. Neither weather nor temperature enters the shipped estimator. The prior feature code shifted past observations and used historical attendance. The live pipeline regenerates deployment-consistent lag values and excludes the attendance dependency.

## Demand corrections

| Date | Meal | Original demand | Served | Turned away | Corrected demand |
|---|---|---:|---:|---:|---:|
| 2023-06-16 | Breakfast | 27,380 | 2,694 | 44 | 2,738 |
| 2024-01-29 | Supper | 63,320 | 6,291 | 41 | 6,332 |
| 2024-08-24 | Supper | 2,860 | 286 | 0 | 286 |
| 2024-09-30 | Lunch | 79,460 | 7,583 | 363 | 7,946 |
| 2025-01-09 | Lunch | 63,070 | 534 | 5,773 | 6,307 |
| 2025-02-06 | Lunch | 71,030 | 7,103 | 0 | 7,103 |

All six corrections equal served plus turned away. The very low preparation on 9 January also affects breakfast and supper. Lunch had 534 prepared and served with 5,773 recorded turnaways. This is a possible service disruption or source anomaly. Verify against actual serving registers before considering it authoritative. The primary fit preserves the supplied row. Its removal changed validation MAE from 195.14 to 197.85 and test MAE from 167.77 to 168.91 after rebuilding all lag features.

The unusually large surpluses and shortage counts can dominate simulated impact. Counts are meal equivalents. Unserved surplus differs from separately measured plate waste. Scenario results require validation on real service data.

## Distribution changes

All 492 validation meals fall outside semester breaks and have mean demand 5,081. In the 495-meal test period, 210 break meals averaged 453 and 285 non-break meals averaged 5,095. The legacy same-weekday baseline MAE was 2,206 on test break meals and 1,072 on test non-break meals, versus 330 overall in validation. This illustrates how a change in semester mix and break boundaries can hurt an average of older same-weekday observations. Other preparation anomalies and shift effects may also contribute.

Sources are the supplied processed, historical, correction, metrics, and prediction CSVs, the attached README, and the available prior project archive (`data/prior/`).

The separately named roadmap and original master prompt were not located. The attached Main-Prompt.txt served as the implementation specification. The prior archive contained analysis code and a notebook but no trained model artifact.
