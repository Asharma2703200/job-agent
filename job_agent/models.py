from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SearchSpec:
    queries: list[str]
    location: str = ""
    date_posted: str = "week"  # day | week | month | any
    remote: list[str] = field(default_factory=list)  # onsite | remote | hybrid
    experience_levels: list[str] = field(default_factory=list)
    easy_apply_only: bool = True
    max_jobs_per_query: int = 10


@dataclass
class Job:
    id: str
    url: str
    title: str = ""
    company: str = ""
    location: str = ""
    description: str = ""
    easy_apply: bool = False


@dataclass
class MatchResult:
    match_percent: float
    deal_breaker: bool
    deal_breaker_reason: str
    reasons: list[str]
    matched_keywords: list[str]
    missing_keywords: list[str]
    must_have: list[str]
    nice_to_have: list[str]

    def is_valid(self, threshold: float) -> bool:
        return self.match_percent >= threshold and not self.deal_breaker


@dataclass
class TailoredCV:
    markdown: str
    ats_score: float
    missing_keywords: list[str]
    attempts: int


@dataclass
class ApplyResult:
    status: str  # submitted | declined | failed | external
    detail: str = ""
    answers: list[tuple[str, str]] = field(default_factory=list)
