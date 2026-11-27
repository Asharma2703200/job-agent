from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .applier import EasyApplyApplier
from .browser import BrowserSession
from .config import Settings
from .cv_builder import build_cv, cv_to_html
from .linkedin import LinkedInClient
from .llm import LLM
from .matcher import evaluate
from .models import Job
from .reporter import Reporter
from .search import parse_search

_FILES = ("search.md", "criteria.md", "cv.md", "apply.md")
_RETRY_LATER = {"failed", "declined", "error"}


@dataclass
class Instructions:
    search: str
    criteria: str
    cv: str
    apply: str


def load_instructions(directory: Path) -> Instructions:
    missing = [f for f in _FILES if not (directory / f).is_file()]
    if missing:
        raise SystemExit(f"Missing instruction file(s) in {directory}: {', '.join(missing)}")
    text = {f: (directory / f).read_text(encoding="utf-8") for f in _FILES}
    return Instructions(text["search.md"], text["criteria.md"], text["cv.md"], text["apply.md"])


def run(settings: Settings, dry_run: bool = False) -> Path:
    reporter = Reporter(settings.runs_dir)
    seen_path = settings.data_dir / "seen_jobs.json"
    seen: set[str] = set(json.loads(seen_path.read_text())) if seen_path.exists() else set()
    submitted = 0

    try:
        reporter.step(f"Loading instructions from {settings.instructions_dir}")
        ins = load_instructions(settings.instructions_dir)
        llm = LLM(settings.anthropic_api_key, settings.model)

        reporter.step("Reading search.md and converting it to LinkedIn search filters")
        spec = parse_search(llm, ins.search)
        reporter.info(json.dumps(spec.__dict__))

        with BrowserSession(settings) as browser:
            linkedin = LinkedInClient(browser.page, reporter)
            applier = EasyApplyApplier(browser.page, llm, reporter, ins.apply, ins.cv)

            reporter.step("Opening LinkedIn and checking login")
            linkedin.ensure_logged_in()

            reporter.step("Searching jobs")
            ids = [i for i in linkedin.search(spec) if i not in seen][: settings.max_jobs_per_run]
            reporter.info(f"{len(ids)} new job(s) to evaluate (already-seen jobs skipped).")

            for n, job_id in enumerate(ids, 1):
                reporter.step(f"Job {n}/{len(ids)} (id {job_id})")
                rec: dict = {"job_id": job_id, "url": f"https://www.linkedin.com/jobs/view/{job_id}/"}
                try:
                    status, note = _process(
                        settings, llm, reporter, linkedin, browser, applier, ins, job_id, rec,
                        dry_run, can_apply=submitted < settings.max_applications_per_run,
                    )
                except Exception as exc:
                    reporter.exception(f"Unexpected error on job {job_id}")
                    status, note = "error", str(exc)[:200]
                rec.update(status=status, note=note)
                reporter.record(**rec)
                reporter.info(f"Result: {status}" + (f" - {note}" if note else ""))
                if status == "submitted":
                    submitted += 1
                if status not in _RETRY_LATER:
                    seen.add(job_id)
                linkedin.pause(2500, 5000)
    finally:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        seen_path.write_text(json.dumps(sorted(seen)))
        reporter.write_report()
    return reporter.run_dir


def _process(settings, llm, reporter, linkedin, browser, applier, ins, job_id, rec, dry_run, can_apply):
    reporter.info("Fetching job details")
    job: Job = linkedin.get_job(job_id)
    rec.update(title=job.title, company=job.company)
    reporter.info(f"{job.title} at {job.company} ({job.location}) - Easy Apply: {job.easy_apply}")
    if not job.description:
        return "skipped_no_description", "Could not read the job description."

    reporter.info("Matching job against criteria.md and cv.md")
    match = evaluate(llm, job, ins.cv, ins.criteria)
    rec["match_percent"] = match.match_percent
    reporter.info(f"Match {match.match_percent:.0f}% (needs {settings.match_threshold:.0f}%)")
    for reason in match.reasons:
        reporter.info(f"  - {reason}")
    if match.deal_breaker:
        return "skipped_deal_breaker", match.deal_breaker_reason
    if not match.is_valid(settings.match_threshold):
        return "skipped_low_match", f"{match.match_percent:.0f}% < {settings.match_threshold:.0f}%"

    reporter.info("Tailoring CV and scoring ATS keyword coverage")
    cv = build_cv(llm, job, ins.cv, match, settings.ats_threshold, settings.ats_max_attempts)
    rec["ats_score"] = cv.ats_score
    reporter.info(f"ATS score {cv.ats_score:.0f}% after {cv.attempts} attempt(s) (needs {settings.ats_threshold:.0f}%)")
    if cv.missing_keywords:
        reporter.info(f"  Not covered (not supported by cv.md): {', '.join(cv.missing_keywords)}")
    job_dir = reporter.job_dir(job_id)
    (job_dir / "cv.md").write_text(cv.markdown, encoding="utf-8")
    pdf = job_dir / "cv.pdf"
    browser.html_to_pdf(cv_to_html(cv.markdown), pdf)
    rec["cv_path"] = str(pdf)
    reporter.info(f"CV saved to {pdf}")
    if cv.ats_score < settings.ats_threshold:
        return "skipped_low_ats", f"{cv.ats_score:.0f}% < {settings.ats_threshold:.0f}%"

    if dry_run:
        return "dry_run_ready", "Passed all checks; not applied (dry run)."
    if not can_apply:
        return "skipped_apply_limit", "MAX_APPLICATIONS_PER_RUN reached."

    reporter.info("Applying")
    result = applier.apply(job, pdf)
    rec["answers"] = result.answers
    return result.status, result.detail
