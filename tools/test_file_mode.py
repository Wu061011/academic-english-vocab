#!/usr/bin/env python3
"""Verify the app still works when index.html is opened directly via file://."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, locale="zh-CN")
        page = context.new_page()
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.goto((ROOT / "index.html").as_uri() + "#/home", wait_until="load")
        page.wait_for_selector(".hero-card")
        assert "477" in page.locator("body").inner_text()
        page.locator("[data-action='start-daily']").click()
        page.wait_for_selector(".flashcard")
        page.locator(".reveal-btn").click()
        page.wait_for_selector(".flash-meaning")
        page.locator("[data-action='rate'][data-rating='2']").click()
        page.wait_for_timeout(100)
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")
        page.locator(".nav-item[data-tab='library']").click()
        page.wait_for_selector(".word-row")
        page.fill("#library-search", "sludge")
        page.wait_for_timeout(100)
        assert page.locator(".word-row").count() >= 4
        context.close()
        browser.close()
    if errors:
        print("ERRORS:", errors)
        raise SystemExit(1)
    print("FILE MODE OK")


if __name__ == "__main__":
    main()
