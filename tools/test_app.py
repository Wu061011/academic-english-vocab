#!/usr/bin/env python3
"""End-to-end smoke test for the vocabulary PWA (mobile viewport)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "previews"
URL = "http://127.0.0.1:8765/"
STORAGE_KEY = "academic-english-vocab-v1"


def srs_state(page):
    raw = page.evaluate("k => localStorage.getItem(k)", STORAGE_KEY)
    return json.loads(raw) if raw else {}


def main() -> None:
    SHOTS.mkdir(exist_ok=True)
    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            locale="zh-CN",
            user_agent=(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 "
                "Mobile/15E148 Safari/604.1"
            ),
        )
        page = context.new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # 1. Home
        page.goto(URL + "#/home", wait_until="networkidle")
        page.wait_for_selector(".hero-card")
        page.add_style_tag(content="*,*::before,*::after{animation-duration:0.001ms !important;transition-duration:0.001ms !important;}")
        page.wait_for_timeout(80)
        body = page.locator("body").inner_text()
        assert "给排水学术英语" in body
        assert "477" in body
        assert "全部 477 张一起过" in body
        assert "每日目标" not in body
        assert page.locator(".track-card.must-track").count() == 1
        assert page.locator(".track-card.recognize-track").count() == 1
        assert "74" in page.locator(".track-card.must-track").inner_text()
        assert "403" in page.locator(".track-card.recognize-track").inner_text()
        assert page.locator(".exam-banner").count() == 1
        assert page.locator(".exam-banner").get_attribute("href") == "./exam/"
        page.screenshot(path=str(SHOTS / "01-home.png"), full_page=True)
        print("home ok")

        # 2. Start all-card review, reveal, rate one card, save & exit
        page.locator("[data-action='start-all']").click()
        page.wait_for_selector(".flashcard")
        full_state = srs_state(page)
        assert len(full_state["session"]["queue"]) == 477, len(full_state["session"]["queue"])
        assert full_state["session"]["source"] == "all"
        first_term = page.locator(".flash-term").inner_text()
        assert page.locator("[data-action='reveal-card']").count() >= 1
        page.locator(".reveal-btn").click()
        page.wait_for_selector(".flash-meaning")
        assert page.locator(".rating-grid").count() == 1
        page.screenshot(path=str(SHOTS / "02-flashcard-back.png"), full_page=True)
        page.locator("[data-action='rate'][data-rating='2']").click()
        page.wait_for_timeout(120)
        state = srs_state(page)
        assert state["session"]["index"] == 1, state["session"]
        assert state["cards"], "card state should persist"
        # exit and verify resume card on home
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")
        assert "继续上次复习" in page.locator("body").inner_text()
        assert "2 / 477" in page.locator("body").inner_text()
        page.screenshot(path=str(SHOTS / "03-home-resume.png"), full_page=True)
        print("all-card flashcard + resume ok:", first_term)

        # 3. Resume, verify the full-review queue continues, exit again
        page.locator("[data-action='resume-session']").click()
        page.wait_for_selector(".flashcard")
        assert page.locator(".flash-term").count() == 1
        assert page.locator(".study-heading").inner_text().replace("\n", " ").strip().startswith("全部复习")
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")

        # 3b. Must-memorize track: all-card deck + full spelling deck
        page.locator("[data-action='start-must-card']").click()
        page.wait_for_selector(".flashcard")
        st = srs_state(page)
        assert len(st["session"]["queue"]) == 74 and st["session"]["source"] == "must-card"
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")
        page.locator("[data-action='start-must-spell']").click()
        page.wait_for_selector("#spell-input")
        st = srs_state(page)
        assert len(st["session"]["queue"]) == 74
        assert st["session"]["source"] == "must-spell" and st["session"]["type"] == "spelling"
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")

        # 3c. Recognition track: reveal → known / unknown → resume
        page.locator("[data-action='start-recognize']").click()
        page.wait_for_selector(".recognize-card")
        st = srs_state(page)
        assert len(st["session"]["queue"]) == 403 and st["session"]["source"] == "recognize"
        page.locator(".recognize-study .reveal-btn").click()
        page.wait_for_selector(".recognize-card .flash-meaning")
        page.screenshot(path=str(SHOTS / "03b-recognize.png"), full_page=True)
        page.locator("[data-action='recognize-rate'][data-result='known']").click()
        page.wait_for_timeout(120)
        st = srs_state(page)
        assert st["session"]["index"] == 1
        recog_id = st["session"]["queue"][0]
        assert st["cards"][recog_id]["recogSeen"] == 1
        assert st["cards"][recog_id]["recogLastResult"] == "known"
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")
        assert "2 / 403" in page.locator("body").inner_text()
        print("must-card + must-spell + recognize ok")

        # 4. Library search + star + detail sheet
        page.locator(".nav-item[data-tab='library']").click()
        page.wait_for_selector("#library-search")
        page.fill("#library-search", "turbidity")
        page.wait_for_timeout(120)
        rows = page.locator("#library-list .word-row")
        assert rows.count() >= 1, "search should match turbidity"
        assert "浊度" in page.locator("#library-list").inner_text()
        page.screenshot(path=str(SHOTS / "04-library-search.png"), full_page=True)
        rows.first.locator(".star-btn").click()
        page.wait_for_timeout(100)
        rows.first.locator(".word-main").click()
        page.wait_for_selector(".sheet-panel")
        assert "PDF 页码" in page.locator(".sheet-panel").inner_text()
        page.screenshot(path=str(SHOTS / "05-word-detail.png"))

        # single-card spelling drill inside the sheet
        drill_term = page.locator(".sheet-term-row h2").inner_text()
        page.locator("[data-action='sheet-spell']").click()
        page.wait_for_selector(".drill-panel")
        assert "听发音" in page.locator(".drill-panel").inner_text()
        page.locator("#drill-input").fill("zzzz")
        page.locator("[data-action='drill-check']").click()
        page.wait_for_selector(".spell-diff .miss")
        page.screenshot(path=str(SHOTS / "05b-spelling-drill.png"))
        page.locator("[data-action='drill-again']").click()
        page.wait_for_timeout(80)
        page.locator("#drill-input").fill(drill_term)
        page.locator("[data-action='drill-check']").click()
        page.wait_for_selector(".drill-panel .feedback.ok")
        page.locator(".drill-panel [data-action='close-sheet']").last.click()
        page.wait_for_timeout(120)
        assert page.locator(".sheet").is_hidden()
        print("library + detail + spelling drill ok:", drill_term)

        # 5. Quiz: force first answer wrong, remaining correct
        page.locator(".nav-item[data-tab='home']").click()
        page.wait_for_selector(".hero-card")
        page.locator("[data-action='start-quiz']").click()
        page.wait_for_selector(".option-btn")
        for q_index in range(10):
            page.wait_for_selector(".option-btn")
            state = srs_state(page)
            current = state["session"]["current"]
            correct = current["correctIndex"]
            state_words = page.evaluate("() => window.VOCAB_DATA.words")
            word = next(w for w in state_words if w["id"] == current["wordId"])
            if q_index == 0:
                choice = (correct + 1) % len(current["options"])
                page.locator(f".option-btn[data-index='{choice}']").click()
                page.wait_for_selector(".feedback.bad")
                page.screenshot(path=str(SHOTS / "06-quiz-feedback.png"), full_page=True)
            else:
                page.locator(f".option-btn[data-index='{correct}']").click()
                page.wait_for_selector(".feedback.ok")
            # make sure the answer belongs to the intended word
            assert word["id"] == current["wordId"]
            page.locator("[data-action='next-question']").click()
            page.wait_for_timeout(90)
        page.wait_for_selector(".result-study")
        assert "测验完成" in page.locator(".result-study").inner_text()
        page.screenshot(path=str(SHOTS / "07-quiz-result.png"), full_page=True)
        page.locator("[data-action='exit-study']").last.click()
        page.wait_for_selector(".hero-card")
        print("quiz ok")

        # 6. Wrong-answer book
        page.locator(".nav-item[data-tab='book']").click()
        page.wait_for_selector(".segmented")
        assert page.locator(".word-list .word-row").count() >= 1
        book_text = page.locator(".word-list").inner_text()
        assert "错 " in book_text and " 次" in book_text
        page.screenshot(path=str(SHOTS / "08-wrong-book.png"), full_page=True)
        print("book ok")

        # 7. Spelling: wrong then correct, exit
        page.locator(".nav-item[data-tab='home']").click()
        page.wait_for_selector(".hero-card")
        page.locator("[data-action='start-spelling']").click()
        page.wait_for_selector("#spell-input")
        page.locator("[data-action='spell-hint']").click()
        page.wait_for_selector(".hint-line")
        state = srs_state(page)
        wid = state["session"]["current"]["wordId"]
        words = page.evaluate("() => window.VOCAB_DATA.words")
        term = next(w["term"] for w in words if w["id"] == wid)
        page.locator("#spell-input").fill("zzzz")
        page.locator("[data-action='spell-check']").click()
        page.wait_for_selector(".feedback.bad")
        assert "拼写正确" not in page.locator(".feedback").inner_text()
        assert page.locator(".spell-diff .miss").count() > 0
        page.screenshot(path=str(SHOTS / "09-spelling-feedback.png"), full_page=True)
        page.locator("[data-action='next-question']").click()
        page.wait_for_timeout(120)
        state = srs_state(page)
        wid2 = state["session"]["current"]["wordId"]
        term2 = next(w["term"] for w in words if w["id"] == wid2)
        page.locator("#spell-input").fill(term2)
        page.locator("[data-action='spell-check']").click()
        page.wait_for_selector(".feedback.ok")
        page.locator("[data-action='exit-study']").first.click()
        page.wait_for_selector(".hero-card")
        print("spelling ok", term, "/", term2)

        # 8. Stats + settings
        page.locator(".nav-item[data-tab='stats']").click()
        page.wait_for_selector(".stat-grid")
        stats_text = page.locator("body").inner_text()
        assert "词卡构成" in stats_text
        assert "拼写练习" in stats_text
        assert "复习轨道" in stats_text
        assert "每日目标" not in stats_text
        assert page.locator(".track-stats-grid").count() == 1
        assert page.locator(".spell-progress-card").count() == 1
        page.locator("[data-action='toggle-speech']").click()
        page.wait_for_timeout(100)
        assert srs_state(page)["settings"]["speech"] is False
        page.locator("[data-action='toggle-speech']").click()
        page.screenshot(path=str(SHOTS / "10-stats.png"), full_page=True)
        print("stats ok")

        # 9. All word list from library (full dataset rendered)
        page.locator(".nav-item[data-tab='library']").click()
        page.wait_for_selector(".word-row")
        # clear search if present
        if page.locator(".search-clear").count():
            page.locator(".search-clear").click()
        page.wait_for_timeout(150)
        assert page.locator(".word-row").count() == 477
        page.locator("[data-action='set-tier'][data-tier='must']").click()
        page.wait_for_timeout(120)
        assert page.locator(".word-row").count() == 74
        page.locator("[data-action='set-tier'][data-tier='recognize']").click()
        page.wait_for_timeout(120)
        assert page.locator(".word-row").count() == 403
        page.locator("[data-action='set-tier'][data-tier='all']").click()
        page.wait_for_timeout(120)
        assert page.locator(".word-row").count() == 477
        print("tier filters 74 / 403 / 477 ok")
        print("full library 477 ok")

        # 10. Service worker offline reload (second fresh context)
        sw_ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            service_workers="allow",
            locale="zh-CN",
        )
        sw_page = sw_ctx.new_page()
        sw_errors = []
        sw_page.on("pageerror", lambda err: sw_errors.append(str(err)))
        sw_page.goto(URL + "#/home", wait_until="networkidle")
        sw_page.evaluate("() => navigator.serviceWorker.ready")
        sw_page.wait_for_timeout(600)
        sw_page.reload(wait_until="networkidle")
        sw_ctx.set_offline(True)
        sw_page.reload(wait_until="domcontentloaded")
        sw_page.wait_for_selector(".hero-card", timeout=8000)
        assert "给排水学术英语" in sw_page.locator("body").inner_text()
        sw_ctx.set_offline(False)
        sw_ctx.close()
        print("offline service worker ok")

        context.close()
        browser.close()

    if console_errors:
        print("CONSOLE ERRORS:")
        for e in console_errors:
            print(" -", e)
    if page_errors:
        print("PAGE ERRORS:")
        for e in page_errors:
            print(" -", e)
    if console_errors or page_errors or sw_errors:
        raise SystemExit(1)
    print("ALL OK")


if __name__ == "__main__":
    main()
