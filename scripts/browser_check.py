"""Optional end-to-end tests against a local test server and its disposable database."""
import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    parser.add_argument("--screenshots", type=Path, default=Path("docs/screenshots"))
    args = parser.parse_args()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1536, "height": 1050}, accept_downloads=True)
        exceptions = []
        page.on("pageerror", lambda error: exceptions.append(str(error)))

        def ready(title):
            expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible(timeout=25000)
            expect(page.get_by_test_id("stException")).to_have_count(0)

        def navigate(label, title):
            page.get_by_text(label, exact=True).first.click()
            ready(title)

        def capture(filename):
            page.evaluate("""() => {
                window.scrollTo(0, 0);
                const main = document.querySelector('[data-testid="stMain"]');
                if (main) main.scrollTop = 0;
            }""")
            page.wait_for_timeout(650)
            expect(page.get_by_test_id("stException")).to_have_count(0)
            page.screenshot(path=args.screenshots / filename, animations="disabled")

        page.goto(args.url)
        ready("Overview")
        expect(page.get_by_test_id("stPlotlyChart").first).to_be_visible(timeout=15000)
        capture("01-overview.png")
        page.get_by_text("Monthly", exact=True).click()
        expect(page.get_by_role("heading", name="Average demand by weekday")).to_be_visible()
        page.get_by_role("button", name="Open AI forecast").click()
        ready("AI demand forecast")
        page.get_by_role("button", name="Generate forecast").click()
        expect(page.get_by_text("Recorded comparison", exact=False)).to_be_visible()
        capture("03-forecast.png")
        page.get_by_role("button", name="Save forecast").click()
        expect(page.get_by_text("Forecast saved.", exact=True)).to_be_visible()
        expect(page.get_by_text("Saved forecasts", exact=True)).to_be_visible()
        page.get_by_text("Upcoming meal", exact=True).click()
        expect(page.get_by_text("Latest recorded date", exact=False)).to_be_visible()
        page.get_by_role("button", name="Generate forecast").click()
        expect(page.get_by_text("Limited or stale history.", exact=False)).to_be_visible()

        navigate("Impact reports", "Sustainability impact")
        expect(page.get_by_test_id("stPlotlyChart").first).to_be_visible()
        capture("04-impact.png")
        with page.expect_download() as simulated:
            page.get_by_role("button", name="Download simulation CSV").click()
        assert simulated.value.suggested_filename == "impact-simulation.csv"

        navigate("Model insights", "Model insights")
        expect(page.get_by_test_id("stPlotlyChart").first).to_be_visible()
        capture("05-model.png")
        navigate("Meal records", "Meal records")
        capture("02-records.png")
        page.get_by_text("Add record", exact=True).click()
        page.get_by_role("spinbutton", name="Meals prepared").fill("10")
        page.get_by_role("spinbutton", name="Meals served").fill("11")
        page.get_by_role("button", name="Add meal record").click()
        expect(page.get_by_text("Meals served cannot exceed meals prepared.", exact=True)).to_be_visible()
        page.get_by_role("spinbutton", name="Meals prepared").fill("15")
        page.get_by_role("button", name="Add meal record").click()
        expect(page.get_by_text("Meal record saved.", exact=True)).to_be_visible()
        page.get_by_text("Import CSV", exact=True).click()
        page.locator('input[type="file"]').set_input_files({
            "name": "browser-test.csv",
            "mimeType": "text/csv",
            "buffer": b"date,meal_type,meals_prepared,meals_served,students_turned_away\n2026-01-04,Lunch,10,9,0\n2026-01-04,Lunch,10,9,0\n",
        })
        expect(page.get_by_text("1 accepted · 1 invalid or duplicate", exact=True)).to_be_visible()
        page.get_by_role("button", name="Import accepted rows").click()
        expect(page.get_by_text("Imported 1 meal record.", exact=True)).to_be_visible()
        with page.expect_download() as template:
            page.get_by_role("button", name="Download CSV template").click()
        assert template.value.suggested_filename == "meal-template.csv"
        navigate("Settings & about", "Settings and about")
        capture("06-settings.png")
        page.get_by_role("spinbutton", name="Avoidable cost per meal (₹)").fill("17")
        page.get_by_role("button", name="Save settings").click()
        expect(page.get_by_text("Settings saved.", exact=True)).to_be_visible()
        page.reload()
        ready("Overview")
        navigate("Settings & about", "Settings and about")
        expect(page.get_by_role("spinbutton", name="Avoidable cost per meal (₹)")).to_have_value("17.00")
        assert not exceptions, exceptions
        browser.close()
    print("Chromium verified six pages, charts, filters, replay, upcoming forecast, forecast saving, record validation and creation, CSV import and export, and persistent settings.")


if __name__ == "__main__":
    main()
