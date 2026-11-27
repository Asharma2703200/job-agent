import json

import pytest

from job_agent.cv_builder import ats_score, keyword_present
from job_agent.llm import extract_json, strip_fences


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
