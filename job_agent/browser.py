from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

from .config import Settings


class BrowserSession:
    """Persistent Chromium profile so the LinkedIn login survives between runs."""

    def __init__(self, settings: Settings):
        self._settings = settings

    def __enter__(self) -> "BrowserSession":
        self._pw = sync_playwright().start()
        self._ctx = self._pw.chromium.launch_persistent_context(
            str(self._settings.browser_profile_dir),
            headless=self._settings.headless,
            viewport={"width": 1280, "height": 900},
        )
        self.page = self._ctx.pages[0] if self._ctx.pages else self._ctx.new_page()
        return self

    def __exit__(self, *exc) -> None:
        self._ctx.close()
        self._pw.stop()

    def html_to_pdf(self, html: str, path: Path) -> None:
        # page.pdf() only works in headless Chromium, so use a separate headless browser.
        browser = self._pw.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_content(html)
            page.pdf(path=str(path), format="A4", margin={"top": "15mm", "bottom": "15mm", "left": "15mm", "right": "15mm"})
        finally:
            browser.close()
