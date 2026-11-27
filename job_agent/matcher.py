from __future__ import annotations

from .llm import LLM
from .models import Job, MatchResult

_SYSTEM = """You are a strict recruiter-grade job-fit evaluator.
Compare the candidate CV with the job posting using the candidate's criteria.
Score only on evidence in the CV; never assume skills the CV does not show.

Return JSON with keys:
- match_percent: number 0-100, the share of the job's requirements the candidate demonstrably meets, adjusted by the criteria
- deal_breaker: true if any deal-breaker in the criteria applies to this job
- deal_breaker_reason: string ("" if none)
- reasons: list of short strings explaining the score
- matched_keywords: list of job keywords the CV covers
- missing_keywords: list of job keywords the CV lacks
- jd_keywords: {"must_have": [...], "nice_to_have": [...]} concrete hard skills, tools, technologies,
  certifications and role terms (1-3 words each) exactly as written in the posting, at most 30 in total"""


def evaluate(llm: LLM, job: Job, cv_md: str, criteria_md: str) -> MatchResult:
    user = (
        f"# CRITERIA\n{criteria_md}\n\n# CANDIDATE CV\n{cv_md}\n\n"
        f"# JOB\nTitle: {job.title}\nCompany: {job.company}\nLocation: {job.location}\n\n{job.description[:12000]}"
    )
    data = llm.ask_json(_SYSTEM, user)
    kw = data.get("jd_keywords", {})
    return MatchResult(
        match_percent=float(data.get("match_percent", 0)),
        deal_breaker=bool(data.get("deal_breaker", False)),
        deal_breaker_reason=data.get("deal_breaker_reason", "") or "",
        reasons=list(data.get("reasons", [])),
        matched_keywords=list(data.get("matched_keywords", [])),
        missing_keywords=list(data.get("missing_keywords", [])),
        must_have=list(kw.get("must_have", [])),
        nice_to_have=list(kw.get("nice_to_have", [])),
    )
