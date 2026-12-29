from playwright.sync_api import sync_playwright
from pathlib import Path
import os

d = Path(os.environ["D"])
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/usr/bin/chromium", headless=True, args=["--no-sandbox"]
    )
    page = b.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_content((d / "dashboard.html").read_text())
    assert page.locator("#results tr").count() == 20
    page.locator("#search").fill("xTaskCreate")
    page.locator("#project").select_option(label="STM32F746")
    assert "xTaskGenericCreate" in page.locator("#results").inner_text()
    page.locator("#search").fill("does-not-exist")
    assert page.locator("#results tr").count() == 0
    assert not errors, errors
    print(
        "offline HTML: render, pagination size, cross filter, macro and zero-result cases passed"
    )
    b.close()
