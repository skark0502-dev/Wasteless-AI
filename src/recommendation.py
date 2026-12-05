from math import ceil, isfinite

import numpy as np

STRATEGIES = {"Waste reduction": 50, "Balanced": 75, "Shortage prevention": 90}
MIN_POSITIVE_ERRORS = 15


def recommend(demand, strategy, fixed_pct, residuals):
    if not isfinite(demand) or demand < 0 or not isfinite(fixed_pct) or not 0 <= fixed_pct <= 100:
        raise ValueError("Demand must be finite and nonnegative. Buffer must be 0–100%.")
    if strategy not in ("Fixed percentage", *STRATEGIES):
        raise ValueError("Choose a supported buffer strategy.")
    residuals = np.asarray(residuals, dtype=float)
    residuals = residuals[np.isfinite(residuals)]
    positive = residuals[residuals > 0]
    fallback = strategy in STRATEGIES and len(positive) < MIN_POSITIVE_ERRORS
    buffer = demand * fixed_pct / 100
    if strategy in STRATEGIES and not fallback:
        buffer = float(np.percentile(positive, STRATEGIES[strategy]))
    quantity = ceil(demand + buffer)
    low, high = (None, None)
    risk = None
    if len(residuals) >= MIN_POSITIVE_ERRORS:
        low, high = [max(0, round(demand + x)) for x in np.percentile(residuals, [10, 90])]
        risk = float(np.mean(residuals > quantity - demand))
    return {"quantity": quantity, "buffer": buffer, "added": quantity - ceil(demand),
            "buffer_pct": buffer / demand * 100 if demand else None,
            "fallback": fallback, "range": (low, high), "risk": risk}


def simulate(frame, strategy, pct, residuals, cost=None, shortage_cost=None, weight=None, emissions=None):
    x = frame.copy()
    x["recommended"] = [recommend(d, strategy, pct, residuals.get(m, []))["quantity"]
                        for d, m in zip(x.prediction, x.meal_type)]
    for name, column in (("traditional", "meals_prepared"), ("ai", "recommended")):
        delta = x[column] - x.meals_demanded
        x[name + "_surplus"] = delta.clip(lower=0)
        x[name + "_shortage"] = (-delta).clip(lower=0)
    x["surplus_avoided"] = x.traditional_surplus - x.ai_surplus
    x["extra_shortage"] = x.ai_shortage - x.traditional_shortage
    x["preparation_reduction"] = x.meals_prepared - x.recommended
    if cost is not None:
        x["potential_savings_inr"] = x.surplus_avoided * cost
    if cost is not None and shortage_cost is not None:
        x["net_scenario_value_inr"] = x.potential_savings_inr - x.extra_shortage * shortage_cost
    if weight is not None:
        x["estimated_kg"] = x.surplus_avoided * weight
        if emissions is not None:
            x["estimated_co2e_kg"] = x.estimated_kg * emissions
    return x
