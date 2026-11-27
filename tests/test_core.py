import json
import sqlite3
from urllib.parse import parse_qs, urlparse

import pytest

from job_agent.cv_builder import ats_score, keyword_present
from job_agent.llm import extract_json, strip_fences
from job_agent.linkedin import build_search_url
from job_agent.matcher import WEIGHTS, evaluate, weighted_score
from job_agent.models import Job, MatchResult, SearchSpec
from job_agent.tracking import JobTracker
from job_agent.applier import EasyApplyApplier


def test_keyword_present_handles_symbols_and_boundaries():
    assert keyword_present("Expert in C++ and C#", "C++")
    assert keyword_present("Expert in C++ and C#", "c#")
    assert not keyword_present("javascript developer", "java")


def test_ats_score_weights_must_have_double():
    score, missing = ats_score("Python and Docker", ["Python", "Kubernetes"], ["Docker"])
    # hits: Python(2) + Docker(1) of total 5
    assert score == 60.0
    assert missing == ["Kubernetes"]


def test_ats_score_without_keywords_is_zero():
    assert ats_score("anything", [], []) == (0.0, [])


def test_extract_json_ignores_surrounding_text():
    assert extract_json('Sure:\n{"a": 1}\nDone') == {"a": 1}
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_strip_fences():
    assert strip_fences("```markdown\n# CV\n```") == "# CV"
    assert json.loads(strip_fences('```json\n{"a":1}\n```')) == {"a": 1}


def test_weighted_score_uses_configured_category_weights():
    scores = {category: 100 for category in WEIGHTS}
    scores["technical_skill_match"] = 80
    assert weighted_score(scores) == 95.0


def test_match_recommendations_follow_review_bands():
    result = MatchResult(75, False, "", [], [], [], [], [])
    assert result.recommendation == "apply_after_review"
    result.match_percent = 65
    assert result.recommendation == "human_review"
    result.deal_breaker = True
    assert result.recommendation == "reject"


def test_evaluate_returns_structured_jd_and_verifies_evidence():
    class FakeLLM:
        def ask_json(self, _system, _user):
            return {
                "jd_analysis": {
                    "job": {
                        "title": "Senior Backend Engineer",
                        "company": "Example",
                        "location": "London",
                        "employment_type": "Full-time",
                        "remote_policy": "Hybrid",
                        "experience_required": {"min": 5, "max": 8},
                    },
                    "requirements": {
                        "programming_languages": ["Python"],
                        "frameworks": ["FastAPI"],
                        "databases": ["PostgreSQL"],
                        "cloud": ["AWS"],
                        "architecture": ["Microservices"],
                        "domain": ["Payments"],
                        "ai_ml": ["LLMs"],
                    },
                    "mandatory_requirements": ["Python"],
                    "preferred_requirements": ["LLMs"],
                    "responsibilities": ["Build APIs"],
                    "education_requirements": ["Computer Science degree"],
                    "certifications": [],
                    "work_authorization": ["UK"],
                    "visa_sponsorship": "Available",
                },
                "score_breakdown": {category: 80 for category in WEIGHTS},
                "deal_breaker": False,
                "deal_breaker_reason": "",
                "reasons": ["Python is supported by the CV."],
                "matched_keywords": ["Python"],
                "matched_evidence": [{"keyword": "Python", "evidence": "Languages: Python, Java"}],
                "missing_keywords": ["PostgreSQL"],
                "transferable_keywords": ["Related cloud experience"],
                "jd_keywords": {"must_have": ["Python"], "nice_to_have": ["LLMs"]},
            }

    match = evaluate(
        FakeLLM(),
        Job("1", "https://example.test", description="Python role"),
        "Languages: Python, Java",
        "Weighted matching criteria",
    )
    assert match.match_percent == 80.0
    assert match.jd_analysis["job"]["experience_required"] == {"min": 5, "max": 8}
    assert match.matched_evidence == [{"keyword": "Python", "evidence": "Languages: Python, Java"}]
    assert match.recommendation == "apply"


def test_evaluate_rejects_non_cv_evidence():
    class FakeLLM:
        def ask_json(self, _system, _user):
            return {
                "jd_analysis": {
                    "job": {"experience_required": {"min": None, "max": None}},
                    "requirements": {category: [] for category in (
                        "programming_languages", "frameworks", "databases", "cloud",
                        "architecture", "domain", "ai_ml",
                    )},
                    "mandatory_requirements": [],
                    "preferred_requirements": [],
                    "responsibilities": [],
                    "education_requirements": [],
                    "certifications": [],
                    "work_authorization": [],
                    "visa_sponsorship": "Unknown",
                },
                "score_breakdown": {category: 0 for category in WEIGHTS},
                "deal_breaker": False,
                "deal_breaker_reason": "",
                "reasons": [],
                "matched_keywords": ["Python"],
                "matched_evidence": [{"keyword": "Python", "evidence": "Expert in Python"}],
                "missing_keywords": [],
                "transferable_keywords": [],
                "jd_keywords": {"must_have": [], "nice_to_have": []},
            }

    with pytest.raises(ValueError, match="exact excerpt"):
        evaluate(FakeLLM(), Job("1", "https://example.test"), "Languages: Python", "")


def test_job_tracker_keeps_application_history(tmp_path):
    database = tmp_path / "data" / "job_tracker.sqlite3"
    tracker = JobTracker(database)
    tracker.record("run-1", {
        "job_id": "123",
        "title": "Backend Engineer",
        "company": "Example",
        "match_percent": 85,
        "recommendation": "apply",
        "status": "submitted",
    })
    tracker.record("run-2", {
        "job_id": "123",
        "title": "Backend Engineer",
        "company": "Example",
        "match_percent": 85,
        "recommendation": "apply",
        "status": "submitted",
    })
    history = tracker.history(limit=1, status="submitted")
    tracker.close()

    with sqlite3.connect(database) as connection:
        rows = connection.execute(
            "SELECT job_id, run_id, status FROM job_runs ORDER BY id"
        ).fetchall()
    assert rows == [("123", "run-1", "submitted"), ("123", "run-2", "submitted")]
    assert history[0]["status"] == "submitted"
    assert history[0]["match_percent"] == 85


def test_form_option_normalization_requires_exact_match():
    field = {"kind": "select", "options": ["No", "Not applicable"]}
    assert EasyApplyApplier._normalise(field, "NO") == "No"
    assert EasyApplyApplier._normalise(field, "not") is None


def test_checkbox_normalization_rejects_ambiguous_values():
    field = {"kind": "checkbox", "options": []}
    assert EasyApplyApplier._normalise(field, False) is False
    assert EasyApplyApplier._normalise(field, "perhaps") is None


def test_linkedin_search_uses_india_country_filter():
    spec = SearchSpec(queries=["Senior Backend Engineer"], location="India")
    query = parse_qs(urlparse(build_search_url(spec.queries[0], spec)).query)
    assert query["location"] == ["India"]
