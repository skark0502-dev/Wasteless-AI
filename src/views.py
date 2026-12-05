from datetime import date, timedelta
from html import escape
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import DEMO, FLAGS, MEALS, ROOT, SUPPLIED, PROVENANCE
from src.database import FIELDS, REQUIRED
from src.predict import forecast
from src.recommendation import recommend, simulate, STRATEGIES

PALETTE = ["#23875B", "#123C30", "#B26034", "#64988D", "#A4474A"]
BUFFER_OPTIONS = ("Fixed percentage", *STRATEGIES)
FLAG_LABELS = ("Exam week", "Public holiday", "Semester break", "Planned special menu")


def hero(title, subtitle):
    st.html(f'<div class="wl-hero"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>')


def chart(fig, y="Meal equivalents"):
    fig.update_layout(height=305, paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      font={"family": "Arial, sans-serif", "color": "#172B24"},
                      margin={"l": 12, "r": 15, "t": 38, "b": 12},
                      legend={"orientation": "h", "y": 1.15, "title": {"text": ""}},
                      xaxis_title=None, yaxis_title=y)
    fig.update_yaxes(gridcolor="#e8f0e6", zerolinecolor="#d5e3d6")
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


def num(value):
    return f"{value:,.0f}"


def kpis(items):
    for col, item in zip(st.columns(len(items)), items):
        col.metric(*item)


def filters(frame, key):
    left, right = st.columns([1, 1.2])
    start, end = date.fromisoformat(frame.date.min()), date.fromisoformat(frame.date.max())
    days = left.date_input("Date range", (start, end), min_value=start, max_value=end, key=f"{key}_date")
    meals = right.multiselect("Meal types", MEALS, default=MEALS, key=f"{key}_meal")
    if len(days) != 2:
        st.info("Choose the start and end dates.")
        return frame.iloc[0:0]
    return frame.loc[frame.date.between(days[0].isoformat(), days[1].isoformat()) & frame.meal_type.isin(meals)]


def periods(frame, resolution, columns):
    grouped = frame.assign(period=pd.to_datetime(frame.date).dt.to_period(resolution).dt.start_time)
    return grouped.groupby("period", as_index=False)[columns].sum()


def table(frame):
    st.dataframe(frame, hide_index=True, width="stretch")


def csv_button(label, frame, filename):
    st.download_button(label, frame.to_csv(index=False).encode("utf-8"), filename, "text/csv")


def dashboard(ctx):
    hero("Overview", f"{ctx['organization'][0]} · Meal preparation and service")
    st.button("Open AI forecast", type="primary", on_click=lambda: st.session_state.update(page="AI forecast"))
    x = ctx["records"]
    if x.empty:
        st.info("Add or import a meal record to see operations here.")
        return
    x = filters(x, f"overview_{ctx['org']}")
    if x.empty:
        st.info("No meal records match these filters.")
        return
    resolution = st.radio("Chart interval", ["Daily", "Weekly", "Monthly"], index=1, horizontal=True)
    prepared, served, surplus = x[["meals_prepared", "meals_served", "food_wasted"]].sum()
    cost = ctx["settings"]["cost"]
    kpis([("Meals prepared", num(prepared)), ("Meals served", num(served)),
          ("Recorded surplus", num(surplus)), ("Surplus rate", f"{surplus/prepared:.1%}" if prepared else "—"),
          ("Meals with shortages", f"{(x.students_turned_away > 0).mean():.1%}"),
          ("Estimated surplus cost", f"₹{num(surplus * cost)}" if cost else "Set cost")])
    st.caption("Recorded surplus is prepared minus served. Shortage frequency counts meal records with any turnaways.")
    totals = periods(x, {"Daily": "D", "Weekly": "W", "Monthly": "M"}[resolution],
                     ["meals_prepared", "meals_demanded", "students_turned_away"])
    st.subheader("Demand and preparation")
    chart(px.line(totals.rename(columns={"meals_prepared": "Prepared", "meals_demanded": "Demand"}),
                  x="period", y=["Prepared", "Demand"], color_discrete_sequence=PALETTE))
    a, b = st.columns(2)
    with a:
        st.subheader("Surplus by meal")
        meal_surplus = x.groupby("meal_type", as_index=False).food_wasted.sum()
        chart(px.bar(meal_surplus, x="meal_type", y="food_wasted", color_discrete_sequence=PALETTE))
    with b:
        st.subheader("Turnaways over time")
        chart(px.line(totals, x="period", y="students_turned_away", color_discrete_sequence=[PALETTE[2]]))
    st.subheader("Average demand by weekday")
    weekday = pd.to_datetime(x.date).dt.day_name()
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    patterns = x.assign(weekday=weekday).groupby("weekday").meals_demanded.mean().reindex(order).rename_axis("weekday").reset_index()
    chart(px.bar(patterns, x="weekday", y="meals_demanded", color_discrete_sequence=PALETTE))
    top = meal_surplus.sort_values("food_wasted", ascending=False).iloc[0]
    if top.food_wasted > 0:
        st.info(f"Review {top.meal_type.lower()} preparation first. It accounts for {num(top.food_wasted)} surplus meal equivalents in this view. Check turnaways before lowering quantities.")
    a, b = st.columns(2)
    cols = ["date", "meal_type", "meals_prepared", "meals_served", "food_wasted", "students_turned_away"]
    with a:
        st.subheader("Highest-surplus records")
        table(x.nlargest(6, "food_wasted")[cols])
    with b:
        st.subheader("Recent records")
        table(x.sort_values("date", ascending=False)[cols].head(6))


def record_form(db, org, record=None):
    old = record if record is not None else {}
    editing = record is not None
    key = f"record_{org}_{old.get('id', 'new')}"
    with st.form(key):
        a, b = st.columns(2)
        day = a.date_input("Meal date", date.fromisoformat(old["date"]) if editing else date.today())
        meal = b.selectbox("Meal type", MEALS, index=MEALS.index(old["meal_type"]) if editing else 0)
        row = {"date": day.isoformat(), "meal_type": meal}
        for col, field in zip(st.columns(2), ("expected_attendance", "actual_attendance")):
            current = old.get(field)
            row[field] = col.number_input(field.replace("_", " ").capitalize(), min_value=0,
                                          value=int(current) if pd.notna(current) else None, step=1)
        for col, field in zip(st.columns(3), REQUIRED[2:]):
            row[field] = col.number_input(field.replace("_", " ").capitalize(), min_value=0,
                                          value=int(old.get(field, 0)), step=1)
        for col, key_flag, label in zip(st.columns(4), FLAGS, FLAG_LABELS):
            row[key_flag] = col.checkbox(label, value=bool(old.get(key_flag, 0)))
        row["notes"] = st.text_area("Notes", value=old.get("notes", ""), max_chars=2000)
        st.caption("Demand equals served plus turned away. Unserved surplus equals prepared minus served.")
        submitted = st.form_submit_button("Save changes" if editing else "Add meal record", type="primary")
    if submitted:
        try:
            db.save(org, row, int(old["id"]) if editing else None)
        except sqlite3.IntegrityError:
            st.error("A record already exists for this date and meal type.")
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.session_state["record_message"] = "Meal record saved."
            st.rerun()


def data_entry(ctx):
    hero("Meal records", "Capture actual meal outcomes and manage the history used for forecasts.")
    db, org, x = ctx["db"], ctx["org"], ctx["records"]
    if "record_message" in st.session_state:
        st.success(st.session_state.pop("record_message"))
    action = st.radio("Record management", ["Browse and edit", "Add record", "Import CSV"],
                      horizontal=True, key=f"management_{org}", label_visibility="collapsed")
    if action == "Browse and edit":
        if x.empty:
            st.info("This organization has no records. Add one or import a CSV.")
        else:
            view = filters(x, f"records_{org}")
            query = st.text_input("Search dates, meal types or notes").strip()
            if query:
                searchable = view[["date", "meal_type", "notes"]].fillna("").agg(" ".join, axis=1)
                view = view.loc[searchable.str.contains(query, case=False, regex=False).astype(bool)]
            if view.empty:
                st.info("No matching meal records.")
            else:
                view = view.sort_values(["date", "meal_type"], ascending=[False, True])
                table(view[list(FIELDS)])
                csv_button("Download filtered records", view[list(FIELDS)], "meal-records.csv")
                by_id = view.set_index("id", drop=False)
                record_id = st.selectbox("Select a record to edit or delete", view.id.to_list(), index=None,
                                         format_func=lambda i: f"{by_id.loc[i, 'date']} · {by_id.loc[i, 'meal_type']}",
                                         key=f"edit_{org}")
                if record_id is not None:
                    record_form(db, org, by_id.loc[record_id])
                    confirm = st.checkbox("Confirm permanent deletion", key=f"confirm_{org}_{record_id}")
                    if st.button("Delete selected record", disabled=not confirm):
                        db.delete(org, int(record_id))
                        st.session_state["record_message"] = "Meal record deleted."
                        st.rerun()
    elif action == "Add record":
        record_form(db, org)
    else:
        st.caption("Required columns are date, meal_type, meals_prepared, meals_served and students_turned_away.")
        csv_button("Download CSV template", pd.DataFrame(columns=REQUIRED), "meal-template.csv")
        file = st.file_uploader("Meal records CSV", type="csv", key=f"upload_{org}")
        if file:
            try:
                good, bad = db.preview(org, pd.read_csv(file))
                st.write(f"{len(good):,} accepted · {len(bad):,} invalid or duplicate")
                if good:
                    table(pd.DataFrame(good[:10]))
                if bad:
                    table(pd.DataFrame(bad))
                if st.button("Import accepted rows", disabled=not good, type="primary"):
                    db.import_rows(org, good)
                    st.session_state["record_message"] = f"Imported {len(good):,} meal record{'s' if len(good) != 1 else ''}."
                    st.rerun()
            except (ValueError, UnicodeError, sqlite3.IntegrityError) as exc:
                st.error(f"CSV import could not proceed. {exc}")


@st.cache_data
def replay_data():
    return pd.read_csv(DEMO)


def forecast_page(ctx):
    hero("AI demand forecast", "Estimate demand before preparation, then choose how much extra to make.")
    org, db, model = ctx["org"], ctx["db"], ctx["model"]
    meta = model["metadata"]
    replay = org == 1 and st.radio("Forecast mode", ["Historical replay", "Upcoming meal"],
                                   horizontal=True, key=f"mode_{org}") == "Historical replay"
    mode = "replay" if replay else "upcoming"
    x = replay_data() if replay else ctx["records"]
    if org != 1:
        st.warning("This organization can try a transfer forecast after logging local history. The demo model and its error rates have no local validation.")
    if replay:
        start, end = map(date.fromisoformat, [meta["periods"]["test"]["start"], meta["periods"]["test"]["end"]])
        st.caption("Replay uses the prototype test period, the already-trained model and same-meal observations strictly before the selected date.")
    else:
        start, end = date.today(), date.today() + timedelta(days=365)
        if not x.empty:
            last = date.fromisoformat(x.date.max())
            st.caption(f"Latest recorded date is {last:%d %b %Y}. Select the next meal you are planning.")
    left, right = st.columns(2)
    day = left.date_input("Forecast date", start, min_value=start, max_value=end, key=f"date_{org}_{mode}")
    meal = right.selectbox("Meal to forecast", MEALS, index=1, key=f"meal_{org}_{mode}")
    default = {}
    if replay:
        match = x.loc[(x.date == day.isoformat()) & (x.meal_type == meal)]
        default = match.iloc[0].to_dict() if len(match) else {}
    with st.form(f"forecast_{org}_{mode}_{day}_{meal}"):
        flags = {key: col.checkbox(label, value=bool(default.get(key, 0)), key=f"{org}_{mode}_{day}_{meal}_{key}")
                 for col, key, label in zip(st.columns(4), FLAGS, FLAG_LABELS)}
        submitted = st.form_submit_button("Generate forecast", type="primary")
    key = (org, mode, day, meal)
    if submitted:
        with st.spinner("Estimating demand from earlier meal records…"):
            predicted, features, past = forecast(model, x, day, meal, flags)
        if past.empty:
            st.warning("Forecast unavailable. Add at least one earlier record for the selected meal type.")
            st.session_state.pop("forecast_result", None)
        else:
            st.session_state.forecast_result = (key, predicted, features, past, flags, default)
    result = st.session_state.get("forecast_result")
    if not result or result[0] != key:
        return
    _, predicted, f, past, used_flags, observed = result
    strategy = st.selectbox("Buffer strategy", BUFFER_OPTIONS, index=2, key=f"strategy_{org}",
                            help="Adaptive strategies use the 50th, 75th or 90th percentile of positive validation misses. Higher percentiles add more preparation to cover shortages.")
    pct = st.slider("Fixed buffer / fallback (%)", 0, 100, round(ctx["settings"]["buffer"]), key=f"buffer_{org}")
    residuals = meta["validation_residuals"].get(meal, []) if org == 1 else []
    rec = recommend(predicted, strategy, pct, residuals)
    low, high = rec["range"]
    risk = rec["risk"]
    effective_pct = f"{rec['buffer_pct']:.1f}%" if rec["buffer_pct"] is not None else "—"
    kpis([("Predicted demand", num(predicted)), ("Prepare", num(rec["quantity"])),
          ("Buffer meals", f"+{num(rec['added'])}"), ("Demand range", f"{num(low)}–{num(high)}" if low is not None else "—"),
          ("Shortage indicator", f"{risk:.0%}" if risk is not None else "Uncalibrated")])
    st.caption(f"Effective buffer {effective_pct}. Model {meta['version']}. Demand range and shortage indicator summarize validation errors and are empirical.")
    if rec["fallback"]:
        st.warning("Adaptive calibration has too few comparable positive errors. The fixed buffer applies.")
    days_old = (day - date.fromisoformat(past.date.iloc[-1])).days
    if days_old > 7 or len(past) < 4:
        st.warning(f"Limited or stale history. Latest same-meal outcome is {days_old} days old and {len(past):,} earlier records are available. Treat this as a planning scenario.")
    if replay and observed:
        unchanged = all(int(used_flags[k]) == int(observed[k]) for k in FLAGS)
        label = "Recorded comparison" if unchanged else "Recorded reference for the original flags"
        st.info(f"{label} · demand {num(observed['meals_demanded'])} · preparation {num(observed['meals_prepared'])}.")
    st.subheader("Recent same-meal demand")
    chart(px.line(past.tail(28), x="date", y="meals_demanded", markers=True, color_discrete_sequence=PALETTE))
    active = [label for k, label in zip(FLAGS, FLAG_LABELS) if used_flags[k]]
    recent = f.historical_avg_4.iloc[0]
    difference = predicted - recent
    if abs(difference) >= 1:
        direction = "above" if difference > 0 else "below"
        st.write(f"The forecast is **{num(abs(difference))} meal equivalents {direction}** the recent same-meal average.")
    st.write(f"Up to four recent comparable meals averaged **{num(recent)}**. "
             f"The model received {day:%A} and {day:%B} as calendar inputs. "
             f"Active planning flags: {', '.join(active) if active else 'none'}.")
    if st.button("Save forecast", type="primary"):
        db.save_prediction(org, {
            "forecast_date": day.isoformat(), "meal_type": meal, "predicted_demand": predicted,
            "recommended_quantity": rec["quantity"], "buffer_strategy": strategy,
            "buffer_value": rec["buffer"], "model_version": meta["version"], "mode": mode,
        })
        st.success("Forecast saved.")
    saved = db.predictions(org)
    if not saved.empty:
        with st.expander("Saved forecasts"):
            table(saved.drop(columns=["id", "org"]))


@st.cache_data
def model_table(filename):
    return pd.read_csv(ROOT / "models" / filename)


def reports(ctx):
    hero("Sustainability impact", "Compare recorded preparation with recommendations on the prototype test period.")
    if ctx["org"] != 1:
        st.info("Evaluation reports require chronological predictions from a model evaluated for this organization.")
        return
    st.caption("Scenario uses immutable prototype test outcomes, rolling forecasts and validation-only buffers. Outcome metrics are simulated.")
    x = filters(model_table("test_predictions.csv"), "report")
    if x.empty:
        st.info("No evaluation meals match these filters.")
        return
    a, b, c = st.columns(3)
    strategy = a.selectbox("Simulation buffer strategy", BUFFER_OPTIONS, index=2)
    pct = b.slider("Fixed or fallback buffer (%)", 0, 100, round(ctx["settings"]["buffer"]), key="report_pct")
    cost = c.number_input("Avoidable cost per meal (₹)", min_value=0.0, value=ctx["settings"]["cost"], step=1.0)
    with st.expander("Optional shortage and environmental assumptions"):
        a, b, c = st.columns(3)
        shortage = a.number_input("Shortage penalty per meal (₹)", min_value=0.0, value=ctx["settings"]["shortage_cost"])
        weight = b.number_input("Food weight per meal (kg)", min_value=0.0, value=ctx["settings"]["weight"], step=0.05)
        emissions = c.number_input("Emissions factor (kg CO₂e / kg food)", min_value=0.0, value=ctx["settings"]["emissions"], step=0.1)
    meta = ctx["model"]["metadata"]
    x = simulate(x, strategy, pct, meta["validation_residuals"], cost or None, shortage or None,
                 weight or None, emissions or None)
    totals = x.select_dtypes(include="number").sum()
    base = totals.traditional_surplus
    avoided = totals.surplus_avoided
    pct_reduction = f"{avoided/base:.1%}" if base else "—"
    kpis([("Potential surplus avoided", num(avoided)), ("Surplus reduction", pct_reduction),
          ("Change in shortages", f"{totals.extra_shortage:+,.0f}"), ("Potential surplus savings", f"₹{num(avoided*cost)}" if cost else "Set cost")])
    st.caption("A positive change in shortages means more unmet demand. Cost savings count avoided surplus only. Zero baseline surplus leaves the percentage undefined.")
    if totals.extra_shortage > 0:
        st.warning(f"This strategy increases simulated shortages by {num(totals.extra_shortage)} meal equivalents within these filters.")
    st.write(f"Net preparation reduction **{num(totals.preparation_reduction)}** meal equivalents.")
    if "net_scenario_value_inr" in totals:
        st.write(f"Scenario value after entered shortage penalty **₹{num(totals.net_scenario_value_inr)}**.")
    if "estimated_kg" in totals:
        st.write(f"Estimated surplus mass avoided **{num(totals.estimated_kg)} kg** using the entered weight.")
    if "estimated_co2e_kg" in totals:
        st.write(f"Estimated emissions associated with surplus avoided **{num(totals.estimated_co2e_kg)} kg CO₂e** using both entered factors.")
    interval = st.radio("Report interval", ["Weekly", "Monthly"], horizontal=True)
    columns = ["meals_prepared", "recommended", "traditional_surplus", "ai_surplus", "traditional_shortage",
               "ai_shortage", "surplus_avoided", "extra_shortage"]
    time = periods(x, "W" if interval == "Weekly" else "M", columns)
    names = {"meals_prepared": "Recorded preparation", "recommended": "AI recommendation",
             "traditional_surplus": "Traditional surplus", "ai_surplus": "AI surplus",
             "traditional_shortage": "Traditional shortage", "ai_shortage": "AI shortage"}
    time = time.rename(columns=names)
    st.subheader("Recorded and recommended preparation")
    chart(px.line(time, x="period", y=["Recorded preparation", "AI recommendation"], color_discrete_sequence=PALETTE))
    a, b = st.columns(2)
    for col, label, series in [
        (a, "Preparation surplus", ["Traditional surplus", "AI surplus"]),
        (b, "Unmet demand", ["Traditional shortage", "AI shortage"]),
    ]:
        with col:
            st.subheader(label)
            chart(px.bar(time, x="period", y=series, barmode="group", color_discrete_sequence=PALETTE))
    st.subheader("Results by meal")
    table(x.groupby("meal_type", as_index=False)[columns].sum().rename(columns=names))
    ranked = time.nlargest(1, "surplus_avoided").assign(rank="Most surplus avoided")
    lowest = time.nsmallest(1, "surplus_avoided").assign(rank="Least surplus avoided")
    st.subheader("Best and worst periods by surplus avoided")
    table(pd.concat([ranked, lowest])[["rank", "period", "surplus_avoided", "extra_shortage"]])
    csv_button("Download simulation CSV", x, "impact-simulation.csv")
    st.caption("SDG 12 guides surplus prevention. SDG 13 is relevant when food and emissions assumptions can be independently verified.")


def insights(ctx):
    hero("Model insights", "Examine model selection, error patterns and conditions that limit interpretation.")
    meta = ctx["model"]["metadata"]
    current = model_table("evaluation.csv")
    test = current.query("split == 'test' and model == @selected", local_dict={"selected": meta["selected"]}).iloc[0]
    kpis([("Selected model", meta["selected"]), ("Test MAE", f"{test.MAE:.1f}"),
          ("Test RMSE", f"{test.RMSE:.1f}"), ("Test R²", f"{test.R2:.4f}")])
    st.caption(f"{meta['selected']} had the lowest validation MAE. MAE is the average absolute miss. RMSE weights large misses more. R² compares squared error with variation around the actual mean.")
    st.subheader("Reproduced chronological results")
    table(current.round(4))
    chart(px.bar(current, x="model", y="MAE", color="split", barmode="group", color_discrete_sequence=PALETTE))
    a, b = st.columns(2)
    x = model_table("test_predictions.csv")
    with a:
        st.subheader("Actual versus predicted")
        fig = px.scatter(x, x="meals_demanded", y="prediction", color="meal_type", color_discrete_sequence=PALETTE)
        upper = max(x.meals_demanded.max(), x.prediction.max())
        fig.add_shape(type="line", x0=0, y0=0, x1=upper, y1=upper, line={"dash": "dot", "color": "#64776b"})
        chart(fig, "Predicted meal equivalents")
    with b:
        st.subheader("Residual distribution")
        chart(px.histogram(x, x="residual", nbins=35, color_discrete_sequence=PALETTE), "Meal records")
        st.caption("Positive residuals indicate underprediction. Residual = actual demand minus prediction.")
    if meta["importance"]:
        st.subheader("Random Forest feature importance")
        values = pd.Series(meta["importance"], name="importance").sort_values().rename_axis("feature").reset_index()
        chart(px.bar(values, x="importance", y="feature", orientation="h", color_discrete_sequence=PALETTE), "Model input")
        st.caption("Impurity-based importance describes model use. Correlated inputs can share or distort the ranking.")
    with st.expander("Performance by meal and date splits"):
        table(model_table("performance_by_meal.csv").round(4))
        table(pd.DataFrame.from_dict(meta["periods"], orient="index").rename_axis("split").reset_index())
    with st.expander("Supplied evaluation results"):
        table(pd.read_csv(SUPPLIED / "model_metrics.csv").round(4))
        st.caption("The original baseline averaged the previous four observations for the same weekday and meal. The live pipeline uses the four most recent observations for the meal.")
    st.subheader("Data quality and forecast limits")
    st.write(PROVENANCE)
    st.write("The 9 January 2025 lunch record has 534 served and 5,773 turned away. Its demand remains flagged as unverified. "
             "The sensitivity run removed that row and recomputed the rolling features.")
    st.write("Date groups stay together. Feature preprocessing fits on training dates only. Earlier same-meal demand feeds each rolling forecast. "
             "Current outcomes and current attendance, weather and temperature are excluded. Prior project work viewed the latest period, so independent external performance remains unknown.")


def settings(ctx):
    hero("Settings and about", f"{ctx['organization'][0]} · {ctx['organization'][1]}")
    labels = {"cost": "Avoidable cost per meal (₹)", "buffer": "Default fixed buffer (%)",
              "shortage_cost": "Optional shortage penalty (₹ / meal)", "weight": "Optional average weight (kg / meal)",
              "emissions": "Optional emissions factor (kg CO₂e / kg food)"}
    with st.form(f"settings_{ctx['org']}"):
        cols = st.columns(2)
        values = {key: cols[i % 2].number_input(labels[key], min_value=0.0,
                  max_value=100.0 if key == "buffer" else None, value=ctx["settings"][key],
                  step=0.1 if key in ("weight", "emissions") else 1.0)
                  for i, key in enumerate(labels)}
        if st.form_submit_button("Save settings", type="primary"):
            ctx["db"].save_settings(ctx["org"], values)
            st.success("Settings saved.")
    with st.expander("Add an organization"):
        with st.form("new_org"):
            label = st.text_input("Organization name", max_chars=80)
            kind = st.selectbox("Organization type", ["College mess", "Restaurant", "Cafeteria"])
            if st.form_submit_button("Create organization"):
                try:
                    ctx["db"].add_org(label, kind)
                except (ValueError, sqlite3.IntegrityError) as error:
                    st.error(f"Could not create organization. {error}")
                else:
                    st.session_state["organization_created"] = label
                    st.rerun()
        if "organization_created" in st.session_state:
            st.success(f"{st.session_state.pop('organization_created')} created. Select it in the sidebar.")
    st.subheader("About WasteLess AI")
    st.write("Predict Better. Prepare Smarter. Waste Less.")
    st.write("WasteLess AI helps college mess operators estimate demand and evaluate surplus and shortages before choosing preparation quantities.")
    st.write(f"Model version **{ctx['model']['metadata']['version']}**. {PROVENANCE}")
    st.write("Python, Pandas and scikit-learn handle inputs and forecasts. SQLite stores records and saved forecasts. Streamlit and Plotly display the results.")
    st.write("Create a separate organization for real records or a restaurant trial. Import meal periods with the displayed CSV template. "
             "Evaluate a new model against local data before operational use. See the deployment guide for the controlled training command.")
