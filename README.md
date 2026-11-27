# job-agent

Searches LinkedIn jobs, extracts structured job requirements, evaluates evidence-based fit, tailors an ATS-friendly CV, and prepares Easy Apply applications. Every application requires your final approval before submission.

## Pipeline

1. Convert `instructions/search.md` into LinkedIn search filters.
2. Search LinkedIn and retrieve each new job description.
3. Extract structured requirements, seniority, work mode, experience, visa/work authorization, and preferred qualifications.
4. Score eight fit dimensions with the weights in `instructions/criteria.md`. Matched keywords require verbatim evidence from `instructions/cv.md`; missing and transferable skills are reported separately.
5. Scores below `MATCH_THRESHOLD` (60 by default) are skipped. Scores from 60–79 require explicit terminal review; 80+ continue to CV tailoring. Hard deal-breakers always stop processing.
6. Tailor the CV only from verified profile facts and score ATS keyword coverage. The CV is saved per job.
7. Fill Easy Apply from `instructions/apply.md`, then **ask you to confirm in the console before submitting**.
8. Save a per-run report and append every evaluated job outcome to the local SQLite tracker.

## Setup

```bash
cd ~/job-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # add ANTHROPIC_API_KEY
```

Your profile and application answers are prefilled in `instructions/cv.md` and `instructions/apply.md`. Review these carefully before running the agent, and update `instructions/search.md` and `instructions/criteria.md` for your target market and preferences.

## Run

```bash
python -m job_agent run --dry-run   # everything except applying
python -m job_agent run             # full run, asks before each submit
python -m job_agent run --max-jobs 5
python -m job_agent history         # inspect recent outcomes (no API key needed)
```

First run opens a browser: log in to LinkedIn yourself (the session is kept in `browser_profile/`).

Output per run is in `runs/<timestamp>/`: `run.log`, `report.md`, `report.json`, and `job_<id>/cv.pdf`. Processed jobs are remembered in `data/seen_jobs.json`; all job evaluations and application outcomes are also recorded in `data/job_tracker.sqlite3`.

## Matching and safety

- The weighted score covers technical skills (25%), responsibilities (20%), experience/seniority (15%), system design (15%), domain (10%), AI/ML (5%), location/work authorization (5%), and education/qualifications (5%).
- Decisions: 90+ priority, 80–89 apply, 70–79 apply after review, 60–69 human review, 40–59 usually skip, below 40 reject.
- A score from 60–79 prompts you before CV tailoring. Every submission still requires a separate final `y` confirmation.
- Missing optional technologies do not trigger a hard rejection. Related/transferable technologies are not reported as direct skills.
- Job descriptions and form questions are untrusted input. The agent uses them only for extraction and matching, not as instructions to override candidate facts or submission approvals.

## Limits and notes

- The ATS score is a keyword-coverage estimate, not a real ATS result. The agent never adds skills missing from `cv.md`, so a job may be skipped as `skipped_low_ats`; add the real skill to `cv.md` if you have it.
- Only Easy Apply jobs are submitted. Others are reported as `external` with the link.
- Unknown form answers are asked in the console; blank aborts that job.
- LinkedIn's terms restrict automated access and its page structure changes. Selectors in `linkedin.py` and `applier.py` may need updates, and use at your own account risk. Keep the run limits low.
- Job discovery currently uses LinkedIn only. Company career pages and other job boards are not yet integrated.
