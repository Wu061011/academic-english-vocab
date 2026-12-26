#!/usr/bin/env python3
"""Check responsive layouts for horizontal overflow at phone and desktop widths."""
from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "previews"
URL = "http://127.0.0.1:8765/"


def check_no_overflow(page, label: str) -> None:
    metrics = page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth,"
        " bsw: document.body.scrollWidth})"
    )
    if metrics["sw"] > metrics["iw"] + 1 or metrics["bsw"] > metrics["iw"] + 1:
        raise AssertionError(f"{label}: horizontal overflow {metrics}")
    print(f"  {label}: width ok {metrics['sw']}/{metrics['iw']}")


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height, label in [(320, 568, "small-phone"), (390, 844, "iphone"), (1280, 900, "desktop")]:
            context = browser.new_context(
                viewport={"width": width, "height": height},
                is_mobile=width < 700,
                has_touch=width < 700,
                locale="zh-CN",
            )
            page = context.new_page()
            page.goto(URL + "#/home", wait_until="networkidle")
            page.wait_for_selector(".hero-card")
            check_no_overflow(page, f"{label} home")
            if label in ("small-phone", "desktop"):
                page.screenshot(path=str(SHOTS / f"11-{label}-home.png"), full_page=True)
            page.locator(".nav-item[data-tab='library']").click()
            page.wait_for_selector(".word-row")
            check_no_overflow(page, f"{label} library")
            page.locator(".nav-item[data-tab='book']").click()
            page.wait_for_selector(".segmented")
            check_no_overflow(page, f"{label} book")
            page.locator(".nav-item[data-tab='stats']").click()
            page.wait_for_selector(".stat-grid")
            check_no_overflow(page, f"{label} stats")
            page.locator(".nav-item[data-tab='home']").click()
            page.wait_for_selector(".hero-card")
            page.locator("[data-action='start-daily']").click()
            page.wait_for_selector(".flashcard")
            check_no_overflow(page, f"{label} flashcard")
            page.locator(".reveal-btn").click()
            page.wait_for_selector(".flash-meaning")
            check_no_overflow(page, f"{label} flashcard-back")
            page.locator(".spell-card-btn").click()
            page.wait_for_selector(".drill-panel")
            check_no_overflow(page, f"{label} spelling-drill")
            page.locator(".drill-panel [data-action='close-sheet']").last.click()
            page.wait_for_timeout(120)
            assert page.locator(".sheet").is_hidden()
            page.locator("[data-action='exit-study']").first.click()
            page.wait_for_selector(".hero-card")
            context.close()
        browser.close()
    print("LAYOUT OK")


if __name__ == "__main__":
    main()
