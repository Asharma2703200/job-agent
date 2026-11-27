# job-agent

Searches LinkedIn jobs, scores them against your CV, tailors an ATS-friendly CV per job, and fills the Easy Apply form. It prints every step live and writes a report per run.

## Pipeline

1. Read `instructions/search.md` and turn it into LinkedIn filters.
2. Search LinkedIn and open each new job.
3. Score the job against `instructions/criteria.md` and `instructions/cv.md`. Valid only if match >= `MATCH_THRESHOLD` (80) and no deal-breaker.
4. Tailor the CV from `cv.md` (up to `ATS_MAX_ATTEMPTS` rounds) and compute an ATS keyword score. Needs >= `ATS_THRESHOLD` (85). The result is saved as `cv.md` and `cv.pdf`.
5. Open Easy Apply, upload the CV, answer questions from `instructions/apply.md`, then **ask you to confirm in the console before submitting**.

## Setup

```bash
cd ~/job-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # add ANTHROPIC_API_KEY
```

Edit the four files in `instructions/` with your real data.

## Run

```bash
python -m job_agent run --dry-run   # everything except applying
python -m job_agent run             # full run, asks before each submit
python -m job_agent run --max-jobs 5
```

First run opens a browser: log in to LinkedIn yourself (the session is kept in `browser_profile/`).

Output per run is in `runs/<timestamp>/`: `run.log`, `report.md`, `report.json`, and `job_<id>/cv.pdf`. Processed jobs are remembered in `data/seen_jobs.json`; delete it to re-evaluate.

## Limits and notes

- The ATS score is a keyword-coverage estimate, not a real ATS result. The agent never adds skills missing from `cv.md`, so a job may be skipped as `skipped_low_ats`; add the real skill to `cv.md` if you have it.
- Only Easy Apply jobs are submitted. Others are reported as `external` with the link.
- Unknown form answers are asked in the console; blank aborts that job.
- LinkedIn's terms restrict automated access and its page structure changes. Selectors in `linkedin.py` and `applier.py` may need updates, and use at your own account risk. Keep the run limits low.
