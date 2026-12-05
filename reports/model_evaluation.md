# Model evaluation

## Chronological evaluation

| Split | First date | Last date | Meals |
|---|---|---|---:|
| Training | 2023-01-01 | 2025-02-05 | 2,301 |
| Validation | 2025-02-06 | 2025-07-19 | 492 |
| Test | 2025-07-20 | 2025-12-31 | 495 |

| Reproduced model | Validation MAE | Validation RMSE | Validation R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| Recent same-meal average | 605.75 | 773.72 | 0.8329 | 566.18 | 1,073.69 | 0.8455 |
| Linear Regression | 353.88 | 441.64 | 0.9456 | 494.76 | 732.11 | 0.9282 |
| Random Forest | **195.14** | **258.81** | **0.9813** | **167.77** | **242.52** | **0.9921** |

Random Forest (160 trees, minimum leaf size 3, seed 42) ranked first by validation MAE. Test underprediction was 45.45%, overprediction was 54.55% and mean signed prediction minus actual demand was +37.24 meal equivalents. Validation underprediction was 39.23%, with mean signed error +61.30. Meal-level metrics and per-row residuals are in `models/performance_by_meal.csv` and `models/test_predictions.csv`. The app shows the residual distribution and grouped impurity importance.

## Relationship to supplied metrics

The prior Random Forest reported validation MAE **215.89** and test MAE **177.13**. The prior baseline test MAE was **1,553.41**. The shipped pipeline uses the previous four observations for the same meal, an expanding same-meal average, history count and planning inputs. It avoids prior attendance as an operational dependency. The original comparison used a same-weekday moving average as baseline and included prior same-meal attendance in the trained models. Keep the original and reconstructed versions separate when presenting metrics.

Preprocessing and the model fit training rows only. The test period was inspected during earlier project work and serves as a previously viewed rolling evaluation. Earlier recorded test outcomes may feed later test forecasts. Validation errors supply the adaptive percentiles and empirical bands. No independent verified dataset was supplied. The 9 January lunch sensitivity and distribution shift are in the [data audit](data_quality_report.md).

## Simulated operational comparison

The table uses 495 frozen test meals. Positive errors from validation calibrate the adaptive strategies. ₹20 per avoided surplus meal is an illustrative assumption.

| Strategy | Preparation surplus | Unmet demand | Surplus avoided vs recorded | Illustrative avoided surplus cost |
|---|---:|---:|---:|---:|
| Recorded preparation | 290,704 | 70,002 | — | — |
| Waste reduction | 104,562 | 9,438 | 186,142 | ₹37,22,840 |
| Balanced | 153,064 | 3,970 | 137,640 | ₹27,52,800 |
| Shortage prevention | 203,486 | 1,965 | 87,218 | ₹17,44,360 |
| Fixed 5% | 109,117 | 12,151 | 181,587 | ₹36,31,740 |

The simulation assumes preparation can match its recommended quantity and that demand remains the recorded demand. Negative outcomes are retained for individual meals and any filtered scenario where they occur. Food mass and emissions require operator-supplied factors. The table does not establish observed savings or measure plate waste.

**Model version** `1.0-736d04597c`. The bundle records the actual source hash, selected features, fit periods and calibration in `models/model_metadata.json`.
