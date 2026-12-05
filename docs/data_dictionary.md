# WasteLess AI data dictionary

All quantities below are meal equivalents except counts of attendees and rows. Optional quantity fields can be blank. Date and meal uniquely identify one record within an organization.

| Field | Type | Definition and use |
|---|---|---|
| date | ISO date | Local service date, YYYY-MM-DD |
| meal_type | category | Breakfast, Lunch or Supper |
| exam_week, public_holiday, semester_break, special_menu | 0/1 | Planning flags assumed knowable before preparation |
| expected_attendance | optional integer | Operator estimate, stored separately from model inputs |
| actual_attendance / hostel_students_present | optional integer | Actual attendance. Raw/processed input uses the latter name |
| meals_prepared | integer | Meal equivalents prepared for service |
| meals_served | integer | Meal equivalents served. Must be at most preparation |
| students_turned_away | integer | Unserved requests. Assumes one meal equivalent per recorded person |
| meals_demanded | derived integer | Served plus turned away. Training target |
| food_wasted | derived integer | Recorded unserved surplus, prepared minus served. Plate waste requires separate measurement |
| weather, temperature_c | category, decimal | Historical weather and Celsius temperature. Excluded from the shipped model |
| weather_missing, temperature_c_missing | 0/1 | Original missingness markers retained by preprocessing |
| day_of_week, month | category, integer | Derived from date for inference |
| historical_avg_4 | decimal | Live pipeline uses the prior four observations of the same meal type. The legacy column used prior same-weekday/same-meal observations |
| historical_avg_same_meal | decimal | Live pipeline uses all prior same-meal observations. The legacy column used a seven-observation window |
| history_count | integer | Number of prior same-meal observations online. Legacy column capped same-weekday count at four |
| previous_meal_hostel_count | optional integer | Prior attendance in the legacy feature file. Excluded from the shipped model |
| notes | optional text | Operator annotation, excluded from training |
| prediction, residual | decimals | Predicted demand and actual minus predicted. Reproduced evaluation output |
| recommended_quantity | integer | Rounded-up demand plus buffer |
| buffer_value, buffer_strategy | decimal, category | Stored buffer meal equivalents and selected method |
| estimated cost, weight, emissions factor | optional decimals | Illustrative entered assumptions in ₹ per meal, kg per meal and kg CO₂e per kg food |

Required import headers are `date,meal_type,meals_prepared,meals_served,students_turned_away`. The form and import calculate surplus and demand. If either derived column is supplied, it must agree with the calculation.
