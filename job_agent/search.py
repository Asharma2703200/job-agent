from __future__ import annotations

from .llm import LLM
from .models import SearchSpec

_SYSTEM = """You convert a job seeker's free-form search instructions into LinkedIn search filters.
Return JSON with keys:
- queries: list of 1-5 job-title / keyword search strings
- location: string ("" if none)
- date_posted: one of "day", "week", "month", "any"
- remote: subset of ["onsite", "remote", "hybrid"] (empty list = any)
- experience_levels: subset of ["internship", "entry", "associate", "mid_senior", "director", "executive"] (empty = any)
- easy_apply_only: boolean (default true)
- max_jobs_per_query: integer (default 10)
Normalize location to the geographic place only. If the instructions say "India only",
return location exactly as "India" so LinkedIn applies the country filter.
Use only what the instructions state; otherwise use the defaults."""


def parse_search(llm: LLM, search_md: str) -> SearchSpec:
    data = llm.ask_json(_SYSTEM, search_md)
    queries = [q for q in data.get("queries", []) if isinstance(q, str) and q.strip()]
    if not queries:
        raise ValueError("search.md did not yield any search queries.")
    return SearchSpec(
        queries=queries,
        location=data.get("location", "") or "",
        date_posted=data.get("date_posted", "week"),
        remote=list(data.get("remote", [])),
        experience_levels=list(data.get("experience_levels", [])),
        easy_apply_only=bool(data.get("easy_apply_only", True)),
        max_jobs_per_query=int(data.get("max_jobs_per_query", 10)),
    )
