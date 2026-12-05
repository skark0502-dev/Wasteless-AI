# WasteLess AI hackathon demo

## Before presenting

Start the app locally. Open the Campus Mess Demo and confirm the six pages load. Keep the exported screenshots available for a projector or browser failure. Open the PowerPoint in slideshow mode. The sample dates and statistics below refer to prototype data.

## Three-minute pitch

**0:00–0:30 · Problem**

“Every college mess faces the same question before service. How many meals should we prepare? Too many leaves the kitchen with surplus. Too few leaves students who cannot get a meal. Counting only the plates served misses people who were turned away. WasteLess AI records both and uses their sum as demand.”

**0:30–1:05 · Product**

“The mess manager selects the service date and meal and enters information the kitchen knows in advance, such as a semester break or a special menu. The model combines that information with the demand for earlier meals of the same type. It estimates demand before preparation. The manager then decides how much extra to make using a fixed percentage or a buffer based on past forecast misses.”

**1:05–1:45 · Evidence**

“We evaluated three approaches chronologically. The Random Forest had the smallest validation MAE at 195 meal equivalents. On a later 495-meal test period, the MAE was 168. Earlier recorded outcomes were available to later forecasts. The team had previously viewed this test period, and the source remains unverified, so the scores describe the prototype.”

**1:45–2:25 · Preparation trade-off**

“In our Balanced simulation, we applied those forecasts and buffers to the same 495 meals. Calculated surplus fell from about 291,000 to 153,000 meal equivalents. Simulated unmet demand fell from about 70,000 to 4,000. The comparison assumes preparation can follow the recommendation and demand stays unchanged. The optional cost input illustrates what a surplus reduction could mean at an entered cost per meal.”

**2:25–3:00 · Next evidence**

“The tool is runnable on a laptop and records decisions and outcomes in SQLite. We would pilot it in one campus mess before using it to set kitchen quantities. We would check turnaway counts, compare forecast errors during term and break dates and measure what happens when staff act on the recommendation. Now let’s try a lunch forecast and see how the buffer changes the plan.”

## Five-minute live demonstration

| Time | Action | Explain |
|---|---|---|
| 0:00–0:45 | Open Overview. Switch Weekly to Monthly and filter Lunch. | Recorded surplus comes from prepared minus served. Shortage frequency counts records with turnaways. |
| 0:45–1:15 | Open AI forecast. Select Historical replay, 20 July 2025, Lunch. | Replay uses the frozen test history. Calendar inputs can be changed to explore a scenario. |
| 1:15–2:00 | Generate. Point out forecast, recommendation, actual and empirical range. | Forecast inputs stop before the selected date. Actual demand displays after prediction as a reference. |
| 2:00–2:35 | Switch to Fixed percentage and move the slider. Switch to Shortage prevention. | More buffer generally trades surplus for lower shortage risk. Choose the kitchen's policy. |
| 2:35–2:55 | Save forecast and expand Saved forecasts. | SQLite keeps the forecast, model version and policy. |
| 2:55–3:35 | Switch to Upcoming meal, select a meal and toggle a planning flag. Generate. | This demonstrates forward planning and the stale-history warning on the prototype dataset. |
| 3:35–4:25 | Open Impact reports, select Balanced, enter ₹20 avoidable cost, then switch strategy. | Compare surplus and shortages together. The ₹ value is a scenario input. |
| 4:25–5:00 | Open Model insights and show the reproduced results and residual chart. | Explain MAE, time splitting, provenance and why a real pilot is the next validation step. |
