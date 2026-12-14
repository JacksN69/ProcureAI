"""Capture the running local overview using Playwright and installed Microsoft Edge."""
from pathlib import Path
from playwright.sync_api import sync_playwright

if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "docs/images/overview.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.goto("http://127.0.0.1:8501", wait_until="domcontentloaded")
        page.get_by_text("68.02 h", exact=True).wait_for(timeout=90000)
        page.locator(".js-plotly-plot").first.wait_for(timeout=30000)
        page.screenshot(path=str(output))
        print(output)
        browser.close()
