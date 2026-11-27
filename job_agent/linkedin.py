from __future__ import annotations

import random
import re
from urllib.parse import urlencode

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

from .models import Job, SearchSpec
from .reporter import Reporter

_DATE = {"day": "r86400", "week": "r604800", "month": "r2592000"}
_REMOTE = {"onsite": "1", "remote": "2", "hybrid": "3"}
_EXPERIENCE = {"internship": "1", "entry": "2", "associate": "3", "mid_senior": "4", "director": "5", "executive": "6"}

_JOB_CARD = "[data-occludable-job-id], div[data-job-id]"


def build_search_url(query: str, spec: SearchSpec, start: int = 0) -> str:
    params = {"keywords": query, "sortBy": "DD", "start": start}
    if spec.location:
        params["location"] = spec.location
    if spec.date_posted in _DATE:
        params["f_TPR"] = _DATE[spec.date_posted]
    if spec.remote:
        params["f_WT"] = ",".join(_REMOTE[r] for r in spec.remote if r in _REMOTE)
    if spec.experience_levels:
        params["f_E"] = ",".join(_EXPERIENCE[e] for e in spec.experience_levels if e in _EXPERIENCE)
    if spec.easy_apply_only:
        params["f_AL"] = "true"
    return "https://www.linkedin.com/jobs/search/?" + urlencode(params)


class LinkedInClient:
    def __init__(self, page: Page, reporter: Reporter):
        self.page = page
        self.reporter = reporter

    def pause(self, low: int = 1500, high: int = 3500) -> None:
        self.page.wait_for_timeout(random.randint(low, high))

    def _logged_in(self) -> bool:
        blocked = ("/login", "/checkpoint", "/authwall", "/uas/")
        return not any(b in self.page.url for b in blocked) and self.page.locator("#global-nav, nav.global-nav").count() > 0

    def ensure_logged_in(self) -> None:
        self.page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
        self.page.wait_for_timeout(2000)
        if self._logged_in():
            self.reporter.info("Already logged in to LinkedIn.")
            return
        self.reporter.warn("Not logged in. Log in manually in the opened browser window (including any 2FA).")
        input("    Press Enter here once you are logged in... ")
        self.page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
        self.page.wait_for_timeout(2000)
        if not self._logged_in():
            raise RuntimeError("LinkedIn login was not completed.")

    def search(self, spec: SearchSpec) -> list[str]:
        ids: list[str] = []
        for query in spec.queries:
            self.reporter.info(f"Searching: {query!r} in {spec.location or 'any location'}")
            self.page.goto(build_search_url(query, spec), wait_until="domcontentloaded")
            try:
                self.page.wait_for_selector(_JOB_CARD, timeout=15000)
            except PlaywrightTimeout:
                self.reporter.warn(f"No job cards found for {query!r}.")
                continue
            for _ in range(5):  # the results list lazy-loads on scroll
                self.page.evaluate(
                    """() => {
                        const el = document.querySelector('.jobs-search-results-list')
                            || document.querySelector('.scaffold-layout__list');
                        if (el) el.scrollTo(0, el.scrollHeight);
                    }"""
                )
                self.page.wait_for_timeout(1000)
            found = self.page.eval_on_selector_all(
                _JOB_CARD, "els => els.map(e => e.getAttribute('data-occludable-job-id') || e.getAttribute('data-job-id'))"
            )
            new = [i for i in dict.fromkeys(found) if i and i not in ids][: spec.max_jobs_per_query]
            self.reporter.info(f"Found {len(new)} new job(s) for {query!r}.")
            ids.extend(new)
            self.pause()
        return ids

    def _first_text(self, selectors: list[str]) -> str:
        for sel in selectors:
            loc = self.page.locator(sel).first
            if loc.count():
                text = loc.inner_text().strip()
                if text:
                    return text
        return ""

    def get_job(self, job_id: str) -> Job:
        url = f"https://www.linkedin.com/jobs/view/{job_id}/"
        self.page.goto(url, wait_until="domcontentloaded")
        try:
            self.page.wait_for_selector("h1", timeout=15000)
        except PlaywrightTimeout:
            self.reporter.warn("Job page did not load a title in time.")
        self.page.wait_for_timeout(1500)
        rx = re.compile(r"Easy Apply", re.I)
        easy = self.page.get_by_role("button", name=rx).or_(self.page.get_by_role("link", name=rx)).count() > 0
        return Job(
            id=job_id,
            url=url,
            title=self._first_text(["h1"]),
            company=self._first_text(
                [
                    ".job-details-jobs-unified-top-card__company-name",
                    ".jobs-unified-top-card__company-name",
                    ".job-details-jobs-unified-top-card__primary-description-container a",
                ]
            ),
            location=self._first_text(
                [".job-details-jobs-unified-top-card__bullet", ".jobs-unified-top-card__bullet"]
            ),
            description=self._first_text(["#job-details", ".jobs-description__content", ".jobs-box__html-content"]),
            easy_apply=easy,
        )
