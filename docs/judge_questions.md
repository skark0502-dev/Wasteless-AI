# Hackathon judge questions and answers

1. **Why does this problem matter?** Preparing too much consumes ingredients, labour and energy. Preparing too little leaves students without meals. The application lets operators compare both outcomes.
2. **What do you predict?** Meal demand, defined here as the number served plus recorded turnaways.
3. **What is supervised learning?** We learn from examples that contain both input variables and a known demand outcome.
4. **Why Random Forest?** Its validation MAE was 195.14, below 353.88 for Linear Regression and 605.75 for the recent-average baseline.
5. **How does the forest learn?** Each tree learns historical splits that group similar demand values. The model averages its trees' forecasts.
6. **Which inputs does it use?** Meal type, weekday, month, advance planning flags and strictly past demand summaries for the same meal type.
7. **How did you avoid leakage?** We shifted history behind the forecast date, excluded current outcomes and fitted preprocessing only on training dates.
8. **Why split chronologically?** A kitchen predicts later service from earlier observations. Splitting by date also keeps different meals from the same day together.
9. **What does the MAE mean?** On the prototype test period, the forest's average absolute miss was 167.77 meal equivalents per forecast.
10. **How do we read R²?** It compares squared prediction error with variation around the actual mean. A high value can coexist with large errors on individual meal dates.
11. **Where did the data come from?** We inherited project files whose underlying provenance is unverified. We label all resulting numbers as prototype evidence.
12. **Can the model generalize from possibly synthetic data?** That requires a fresh sample from a real kitchen and monitoring over calendar and menu changes.
13. **What was unusual about 9 January 2025?** Lunch recorded 534 served and 5,773 turnaways. We retained the supplied corrected demand, marked the record for verification and ran an exclusion sensitivity check.
14. **How does an adaptive buffer help?** It adds a chosen percentile of past validation underpredictions for the selected meal. Higher percentiles cover larger previous misses.
15. **Do you prevent all shortages?** The recommendation can still fall below actual demand. The reports show remaining shortages and the consequences of selecting a different buffer.
16. **Are the demand range and risk probability guarantees?** They are empirical summaries of past validation residuals. Their usefulness depends on future demand resembling those conditions.
17. **How are rupee savings calculated?** Multiply simulated surplus avoided by an operator-entered avoidable cost. The application also shows shortage changes and optional shortage penalties.
18. **Can a restaurant use it?** It can use an isolated workspace, consistent meal-period records and an explicitly labeled transfer trial. A local model and its risks need separate validation.
19. **How will you retrain?** Export authorized records, run the training command into a candidate directory, review chronological errors and deploy an approved model with its own calibration.
20. **Which parts are AI and which are rules?** The estimator learns how past inputs relate to demand. The buffer and scenario calculations apply transparent operational rules to that estimate.
21. **What should a campus pilot verify first?** Check data collection for unmet demand, assess forecast freshness, run a parallel planning trial and track outcomes after administrators start using the recommendation.
