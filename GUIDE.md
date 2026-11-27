# Job Agent: Complete Guide

This agent searches LinkedIn, extracts structured job requirements, evaluates weighted fit against CV evidence, tailors a CV, and prepares Easy Apply forms. Scores from 60–79 require explicit review; every application requires your final approval before submission. Runs are recorded in Markdown/JSON reports and a local SQLite history.

Contents:

1. What it does
2. Prerequisites
3. One-time setup
4. Fill in your instruction files
5. Log in to LinkedIn
6. Run the agent
7. What you see during a run
8. Output files
9. Architecture
10. Pipeline flow
11. Modules
12. AI / model details
13. ATS score calculation
14. Configuration reference
15. Job statuses
16. Safety and guardrails
17. Troubleshooting
18. Known limits
19. Quick command reference

---

## 1. What it does

| Step | Instruction file | What happens |
|---|---|---|
| 1. Search | `instructions/search.md` | Converts your plain-English search into LinkedIn filters and collects job IDs |
| 2. Analyze and match | `instructions/criteria.md` and `instructions/cv.md` | Extracts structured requirements and calculates an evidence-based weighted score. Hard deal-breakers stop the job |
| 3. Build CV | `instructions/cv.md` | Writes a CV tailored to the job, using only facts from your CV. It must reach an ATS score of 85% or more |
| 4. Review and apply | `instructions/apply.md` | Scores from 60–79 require an initial review; every Easy Apply submission asks you to type `y` before it submits |

---

## 2. Prerequisites

- macOS, Linux or Windows with **Python 3.10+**
- An **Anthropic API key** (https://console.anthropic.com)
- A **LinkedIn account**
- Internet access

---

## 3. One-time setup

```bash
cd ~/job-agent

# 1. Virtual environment (skip if .venv already exists)
python3 -m venv .venv
source .venv/bin/activate

# 2. Dependencies
pip install -r requirements.txt

# 3. Browser used for LinkedIn automation and PDF generation
playwright install chromium

# 4. Settings file
cp .env.example .env
```

Open `.env` and set your API key:

```env
ANTHROPIC_API_KEY=sk-ant-...
```

Check the installation:

```bash
python -m pytest tests -q        # expect: 12 passed
python -m job_agent --help
```

---

## 4. Fill in your instruction files

The profile and application answers are already populated. Review all four files in `instructions/` before running the agent, especially role search location, work authorization, sponsorship, salary, notice period, and optional demographic answers.

### `instructions/search.md`: what to search for
```markdown
- Job titles / keywords: Senior Backend Engineer, Senior Software Engineer, Payment Infrastructure Engineer, Distributed Systems Engineer, AI Backend Engineer
- Location: India only (include roles located anywhere in India; exclude roles outside India)
- Work type: remote or hybrid
- Experience level: mid-senior
- Posted within: past week
- Only Easy Apply jobs: yes
- Max jobs per search term: 10
```

### `instructions/criteria.md`: role targets, evidence, and decision rules
- This file contains the candidate's skill categories, semantic matching examples, weighted score, decision bands, and hard rejection rules.
- Update criteria only when the candidate's real experience or preferences change; the CV remains the source of skill evidence.

### `instructions/cv.md`: your real, complete CV
- This is the **only source of facts** for tailored CVs. The agent never adds skills, employers, dates or numbers that are not in this file.
- Include every true skill and tool you know, because a skill missing from this file cannot appear in the tailored CV.
- Use standard headings: `Summary`, `Skills`, `Experience`, `Education`.

### `instructions/apply.md`: answers for application forms
- Contains the candidate's provided phone, email, location, experience, work authorization, sponsorship, relocation, remote/hybrid, notice, salary, LinkedIn, and demographic answers.
If a question has no answer here, the agent asks you in the terminal.

---

## 5. Log in to LinkedIn

You log in yourself in the browser window the agent opens. **Your password is never stored in code or `.env`, and it is never sent to the AI.**

```mermaid
sequenceDiagram
    participant You
    participant Agent
    participant Browser as Chromium (browser_profile/)
    participant LI as LinkedIn
    Agent->>Browser: open linkedin.com/feed
    Browser->>LI: request feed
    alt already logged in (saved cookies)
        LI-->>Browser: feed page
        Agent-->>You: "Already logged in"
    else not logged in
        LI-->>Browser: login page
        Agent-->>You: "Log in manually, then press Enter"
        You->>Browser: email + password / Google / 2FA
        You->>Agent: press Enter
        Agent->>Browser: reload feed and check the top navigation bar
    end
```

Steps:
1. Keep `HEADLESS=false` in `.env` so the browser window is visible.
2. Run `python -m job_agent run --dry-run --max-jobs 1`.
3. When the terminal says **"Press Enter here once you are logged in"**, log in in the Chromium window and complete any 2FA or security check.
4. Wait for your LinkedIn feed to load, then press **Enter** in the terminal.
5. The session is saved in `browser_profile/`, so later runs log in automatically.

Notes:
- Treat `browser_profile/` like a password. It contains your session cookies and is listed in `.gitignore`.
- To switch accounts or force a fresh login, run `rm -rf ~/job-agent/browser_profile`.

---

## 6. Run the agent

Always activate the environment first:
```bash
cd ~/job-agent && source .venv/bin/activate
```

| Command | What it does |
|---|---|
| `python -m job_agent run --dry-run` | Searches, matches and builds CVs. **Does not apply.** Use this first |
| `python -m job_agent run` | Full pipeline. Asks `y/N` before each submit |
| `python -m job_agent run --max-jobs 5` | Limits how many jobs are evaluated in this run |

Recommended first-time sequence:
1. `python -m job_agent run --dry-run --max-jobs 3`
2. Open `runs/<timestamp>/report.md` and check the match scores and the CVs in `job_<id>/cv.pdf`.
3. Adjust the instruction files if needed.
4. `python -m job_agent run --max-jobs 5`

---

## 7. What you see during a run

```text
20:41:02 [STEP 01] Loading instructions from /Users/you/job-agent/instructions
20:41:02 [STEP 02] Reading search.md and converting it to LinkedIn search filters
20:41:05     {"queries": ["Senior Backend Engineer", "Payment Infrastructure Engineer"], "location": "India", ...}
20:41:06 [STEP 03] Opening LinkedIn and checking login
20:41:09     Already logged in to LinkedIn.
20:41:09 [STEP 04] Searching jobs
20:41:15     Found 10 new job(s) for 'Senior Python Developer'.
20:41:30     14 new job(s) to evaluate (already-seen jobs skipped).
20:41:30 [STEP 05] Job 1/14 (id 4012345678)
20:41:33     Senior Backend Engineer at Acme (Bengaluru, Hybrid) - Easy Apply: True
20:41:33     Matching job against criteria.md and cv.md
20:41:40     Match 86.0% — apply
20:41:40       - 5+ years Python backend matches requirement
20:41:40     Tailoring CV and scoring ATS keyword coverage
20:42:05     ATS score 89% after 2 attempt(s) (needs 85%)
20:42:07     CV saved to runs/20261126-204102/job_4012345678/cv.pdf
20:42:07     Applying
20:42:10     Application form step 1
20:42:11     Uploaded tailored CV.
20:42:14     Answered: How many years of experience do you have with Python? = 6
    ===== READY TO SUBMIT =====
    Senior Python Developer at Acme
    Submit this application? [y/N]: y
20:42:30     Result: submitted
```

The terminal may need your input in these cases:
1. **LinkedIn login**: press Enter after you have logged in.
2. **Unknown form question**: type the answer, or leave it blank to skip that job.
3. **Match review**: scores from 60–79 ask whether to proceed with CV tailoring.
4. **Final submit**: type `y` to submit; anything else discards the application.

---

## 8. Output files

```text
job-agent/
├── runs/
│   └── 20261126-204102/          # one folder per run
│       ├── run.log               # full step-by-step log
│       ├── report.md             # match decision, score breakdown, extracted JD, evidence, ATS, link
│       ├── report.json           # full structured extraction, evidence, form answers and CV paths
│       └── job_4012345678/
│           ├── cv.md             # tailored CV (Markdown)
│           └── cv.pdf            # tailored CV uploaded to LinkedIn
├── data/
│   ├── seen_jobs.json            # job IDs already processed (skipped next time)
│   └── job_tracker.sqlite3       # persistent job evaluations and application outcomes
└── browser_profile/              # saved LinkedIn session
```

- Jobs that end as `failed`, `declined` or `error` are **not** added to `seen_jobs.json`, so they are retried on the next run.
- Delete `data/seen_jobs.json` to re-evaluate every job.
- Each job attempt is appended to `job_runs` in `data/job_tracker.sqlite3`; it retains outcomes across runs.

---

## 9. Architecture

```mermaid
flowchart TD
    CLI["__main__.py<br/>CLI: run, --dry-run, --max-jobs"] --> AG["agent.py<br/>Orchestrator"]
    AG --> CFG["config.py<br/>.env → Settings"]
    AG --> INS[("instructions/<br/>search.md · criteria.md<br/>cv.md · apply.md")]
    AG --> REP["reporter.py<br/>console · run.log · report.md/json"]
    AG --> SEEN[("data/seen_jobs.json")]
    AG --> DB[("data/job_tracker.sqlite3")]

    AG --> S["search.py<br/>search.md → SearchSpec"]
    AG --> BR["browser.py<br/>Playwright persistent Chromium"]
    BR --> LI["linkedin.py<br/>login check · search · scrape job"]
    BR --> PDF["HTML → PDF<br/>(headless Chromium)"]
    AG --> M["matcher.py<br/>match % + JD keywords"]
    AG --> CV["cv_builder.py<br/>tailor CV · ATS score · HTML"]
    AG --> AP["applier.py<br/>Easy Apply form filler"]

    S --> LLM["llm.py<br/>Anthropic Claude"]
    M --> LLM
    CV --> LLM
    AP --> LLM

    LI --> LINKEDIN(("LinkedIn"))
    AP --> LINKEDIN
    LLM --> ANTHROPIC(("Anthropic API"))
```

### Layers

```mermaid
flowchart LR
    subgraph Interface
        CLI[CLI]
    end
    subgraph Orchestration
        AG[agent.py]
        REP[reporter.py]
    end
    subgraph Intelligence
        S[search.py]
        M[matcher.py]
        CV[cv_builder.py]
        LLM[llm.py]
    end
    subgraph Automation
        BR[browser.py]
        LI[linkedin.py]
        AP[applier.py]
    end
    subgraph Data
        INS[instructions/*.md]
        RUNS[runs/]
        SEEN[data/]
        PROF[browser_profile/]
    end
    Interface --> Orchestration --> Intelligence
    Orchestration --> Automation
    Orchestration --> Data
```

---

## 10. Pipeline flow

### Whole run

```mermaid
flowchart TD
    A[Start: python -m job_agent run] --> B[Load .env settings]
    B --> C[Load 4 instruction files]
    C --> D["Claude: search.md → filters"]
    D --> E[Open Chromium with saved profile]
    E --> F{Logged in?}
    F -- no --> G[You log in manually, press Enter]
    G --> H
    F -- yes --> H[Search LinkedIn for each query]
    H --> I[Remove already-seen jobs, cap at MAX_JOBS_PER_RUN]
    I --> J[Process each job]
    J --> K[Save seen_jobs.json]
    K --> L[Write report.md + report.json]
    L --> M[End: print run folder]
```

### Per-job decision flow

```mermaid
flowchart TD
    A[Open job page and scrape details] --> B{Description found?}
    B -- no --> X1[skipped_no_description]
    B -- yes --> C["Extract JD schema + score eight evidence-based categories"]
    C --> D{Deal-breaker?}
    D -- yes --> X2[skipped_deal_breaker]
    D -- no --> E{"Match ≥ configured floor (60%)?"}
    E -- no --> X3[skipped_low_match]
    E -- "60–79%" --> R[Human match review]
    E -- "80%+" --> F
    R -- no --> X3
    R -- yes --> F
    F["Claude: tailor CV (attempt 1..3)"]
    F --> G["Python: ATS keyword score"]
    G --> H{"ATS ≥ 85%?"}
    H -- "no, attempts left" --> F
    H -- "no, out of attempts" --> X4[skipped_low_ats]
    H -- yes --> I[Save cv.md + cv.pdf]
    I --> J{--dry-run?}
    J -- yes --> X5[dry_run_ready]
    J -- no --> K{Application limit reached?}
    K -- yes --> X6[skipped_apply_limit]
    K -- no --> L{Easy Apply available?}
    L -- no --> X7[external]
    L -- yes --> M[Fill Easy Apply form]
    M --> N{You type y?}
    N -- no --> X8[declined]
    N -- yes --> O{"'Application sent' shown?"}
    O -- yes --> X9[submitted]
    O -- no --> X10[failed]
```

The CV is saved as soon as it is built, even when it scores below 85%, so you can review it.

### Easy Apply form loop

```mermaid
sequenceDiagram
    participant AG as Agent
    participant P as LinkedIn page
    participant C as Claude
    participant U as You
    AG->>P: click Easy Apply
    loop each form page (max 12)
        AG->>P: upload tailored CV (resume inputs only)
        AG->>P: read all fields (JS tags each field)
        Note over AG: keep prefilled values, untick "follow company"
        AG->>C: unfilled fields + apply.md + cv.md
        C-->>AG: answers (null if unknown)
        opt answer missing or invalid option
            AG->>U: ask in terminal
            U-->>AG: answer (blank = abort job)
        end
        AG->>P: fill fields
        alt Submit button visible
            AG->>U: show summary, ask y/N
            U-->>AG: y
            AG->>P: Submit and wait for "Application sent"
        else Next / Review button
            AG->>P: click and check validation errors
        end
    end
```

---

## 11. Modules

| File | Responsibility | Main functions / classes |
|---|---|---|
| `job_agent/__main__.py` | Command line: `run`, `history`, `--dry-run`, `--max-jobs` | `main()` |
| `job_agent/config.py` | Loads `.env` into a frozen `Settings` object | `load_settings()`, `Settings` |
| `job_agent/llm.py` | Anthropic client wrapper; JSON extraction with one retry | `LLM.ask()`, `LLM.ask_json()`, `extract_json()` |
| `job_agent/models.py` | Data classes and match decision bands | `SearchSpec`, `Job`, `MatchResult`, `TailoredCV`, `ApplyResult` |
| `job_agent/search.py` | `search.md` → structured filters | `parse_search()` |
| `job_agent/browser.py` | Persistent Chromium session; HTML → PDF | `BrowserSession`, `html_to_pdf()` |
| `job_agent/linkedin.py` | Login check, search URL builder, results scroll, job scraping | `LinkedInClient`, `build_search_url()` |
| `job_agent/matcher.py` | Structured JD extraction, weighted scoring, CV evidence validation | `evaluate()`, `weighted_score()` |
| `job_agent/cv_builder.py` | CV tailoring loop, ATS scoring, CV HTML | `build_cv()`, `ats_score()`, `cv_to_html()` |
| `job_agent/applier.py` | Easy Apply automation | `EasyApplyApplier.apply()` |
| `job_agent/reporter.py` | Step logging and reports | `Reporter.step()`, `write_report()` |
| `job_agent/tracking.py` | Persistent local SQLite job/application history | `JobTracker` |
| `job_agent/agent.py` | Runs the pipeline; review gate; per-job errors; limits; seen jobs | `run()`, `_process()` |
| `tests/test_core.py` | Unit tests for scoring, evidence validation, ATS, JSON, tracking and form validation | 12 tests |

### Tech stack

| Area | Technology |
|---|---|
| Language | Python 3.10+ |
| AI model | Anthropic Claude (`anthropic` SDK, Messages API) |
| Browser automation | Playwright (sync API) + Chromium, persistent profile |
| PDF generation | Markdown → HTML (`markdown` library) → PDF (headless Chromium `page.pdf`) |
| Config | `python-dotenv` + `.env` |
| Logging / reports | Python `logging`, JSON, Markdown |
| Tests | `pytest` |

---

## 12. AI / model details

- **Provider:** Anthropic Claude
- **Default model:** `claude-sonnet-4-5`, set with `ANTHROPIC_MODEL` in `.env`
- **Other models you can set:** `claude-opus-4-1` (higher quality) or `claude-haiku-4-5` (cheaper and faster), if your account has access
- **Call settings:** `max_tokens=4096`, default temperature, no streaming, no tool use, no embeddings, no fine-tuning
- **JSON mode:** `ask_json()` adds "respond with a single JSON object only", extracts the `{...}` part of the reply and retries once if the JSON is invalid

### Where Claude is used

| # | Step | Input | Output | Calls |
|---|---|---|---|---|
| 1 | Search parsing (`search.py`) | `search.md` | queries, location, date, remote, experience, easy_apply, max_jobs | 1 per run |
| 2 | JD analysis/match (`matcher.py`) | `criteria.md`, `cv.md`, scraped metadata, job description (first 18,000 characters) | structured JD, eight category scores, weighted total, decision, mandatory/preferred requirements, matched evidence, missing/transferable skills | 1 per job |
| 3 | CV tailoring (`cv_builder.py`) | job description, `cv.md`, previous draft and missing keywords (attempts 2+) | CV in Markdown | 1–3 per matched job |
| 4 | Form answers (`applier.py`) | `apply.md`, `cv.md`, job summary, unfilled fields with options | `{"answers": {idx: value or null}}` | 1 per form page with empty fields |

### Prompt guardrails

- **Matching:** score only on evidence in the CV; never assume skills.
- **Evidence validation:** every returned matched keyword must include a verbatim CV excerpt. Python rejects invalid score ranges, missing scoring dimensions, and evidence not found in the CV.
- **Weighted scoring:** Python computes the final score from the model's eight category scores using criteria-defined weights. The model cannot choose its own final aggregate score.
- **Review:** 60–79 scores require an explicit `y` before CV tailoring. Every final submission separately requires `y`.
- **CV:** use only facts from `cv.md`; reuse the job posting's wording only where it is true; ATS-friendly layout (standard headings, no tables or columns); at most 2 pages.
- **Form answers:** answer only from `apply.md` and `cv.md`; return `null` when unknown; never guess legal, demographic, salary or work-authorisation answers. Dropdown and radio answers must exactly match an available option, and Python re-checks this.

The model provides category scores; **Python calculates the weighted match and ATS keyword score**. Match category judgments still require human review, especially for scores below 80%.

### Rough cost per run
- A job rejected at the match step: 1 call.
- A job that gets as far as applying: about 1 match call + 1–3 CV calls + 1–4 form calls.
- With 25 jobs per run, expect a few dozen calls. Most tokens go on sending the job description and `cv.md`.

---

## 13. ATS score calculation

1. Claude reads the job posting and lists **must-have** and **nice-to-have** keywords: hard skills, tools, certifications and role terms (up to 30 in total).
2. Python checks which keywords appear in the tailored CV as whole words (case-insensitive):
   - `java` does **not** match `javascript`
   - `C++` and `C#` are matched correctly

$$
\text{ATS} = \frac{2 \times \text{must-have found} + 1 \times \text{nice-to-have found}}{2 \times \text{must-have total} + 1 \times \text{nice-to-have total}} \times 100
$$

Example: must-have = {Python, Kubernetes}, nice-to-have = {Docker}, and the CV contains Python and Docker:

$$
\frac{2 + 1}{4 + 1} \times 100 = 60\%
$$

3. If the score is below 85%, Claude rewrites the CV with the list of missing keywords. It may add a keyword only if your base CV supports it (for example, "Postgres" in your CV becomes "PostgreSQL"). The agent tries up to `ATS_MAX_ATTEMPTS` times and keeps the best draft.

This is a keyword-coverage **estimate**. Real ATS products (Workday, Greenhouse, Lever and others) each score differently.

---

## 14. Configuration reference (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | *(required)* | Your Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-5` | Claude model used for all AI steps |
| `MATCH_THRESHOLD` | `60` | Minimum score considered for a human-review decision; set to 80 to skip all scores below 80 |
| `ATS_THRESHOLD` | `85` | Minimum ATS keyword score % |
| `ATS_MAX_ATTEMPTS` | `3` | Maximum CV rewrite attempts per job |
| `MAX_JOBS_PER_RUN` | `25` | Maximum jobs evaluated per run (`--max-jobs` overrides it) |
| `MAX_APPLICATIONS_PER_RUN` | `10` | Maximum applications submitted per run |
| `HEADLESS` | `false` | `true` hides the browser; keep `false` for login and to watch |

---

## 15. Job statuses (in `report.md`)

| Status | Meaning | Retried next run? |
|---|---|---|
| `submitted` | Application sent and confirmed | No |
| `dry_run_ready` | Passed match and ATS; not applied because of `--dry-run` | No* |
| `skipped_low_match` | Match below `MATCH_THRESHOLD` | No |
| `declined` | Candidate declined match review or final submission | Yes |
| `skipped_deal_breaker` | A deal-breaker in `criteria.md` applies | No |
| `skipped_low_ats` | CV could not truthfully reach `ATS_THRESHOLD` | No |
| `skipped_no_description` | Job description could not be read | No |
| `skipped_apply_limit` | `MAX_APPLICATIONS_PER_RUN` already reached | No* |
| `external` | No Easy Apply; apply manually using the link | No |
| `failed` | Form problem (unknown field, validation error, no confirmation) | Yes |
| `error` | Unexpected error; details in `run.log` | Yes |

\* Remove the job ID from `data/seen_jobs.json`, or delete the file, to process it again.

---

## 16. Safety and guardrails

- **You approve every submit.** Nothing is sent without `y`.
- **No invented facts.** CVs and answers come only from your files.
- **Sensitive answers are never guessed.** Missing legal, salary or visa answers are asked in the terminal.
- **Rate limiting:** random 1.5–5 second pauses between actions, plus per-run caps on jobs and applications.
- **"Follow company" is unticked** automatically.
- **Credentials:** the LinkedIn login is manual; the session is kept only in the local `browser_profile/`; the API key is kept only in `.env`. Both are git-ignored.
- **LinkedIn terms of service** restrict automated access. Use the agent sparingly and at your own account risk.

---

## 17. Troubleshooting

| Problem | Fix |
|---|---|
| `ANTHROPIC_API_KEY is not set` | Create `.env` from `.env.example` and add the key |
| `Missing instruction file(s)` | All four files must exist in `instructions/` |
| `Executable doesn't exist ... chromium` | Run `playwright install chromium` |
| `LinkedIn login was not completed` | Press Enter only after your feed has loaded |
| LinkedIn security check appears during a run | Complete it in the window and rerun |
| `No job cards found` | Loosen the filters in `search.md` (location, date, Easy Apply); LinkedIn may also have changed its page layout |
| Many `skipped_low_ats` | Add real skills you have to `cv.md`, or lower `ATS_THRESHOLD` |
| Many `skipped_low_match` | Broaden `criteria.md`, or lower `MATCH_THRESHOLD` |
| `failed: Could not find a Next/Review/Submit button` | LinkedIn changed its interface; update the selectors in `applier.py` |
| Wrong form answers | Add the exact question and answer to `apply.md` |
| Start fresh | `rm data/seen_jobs.json` (re-evaluate jobs) or `rm -rf browser_profile` (re-login) |

To debug, open `runs/<timestamp>/run.log`. Error stack traces are recorded there.

---

## 18. Known limits

- It has **not yet been tested against live LinkedIn**. LinkedIn's page structure changes often, so the selectors in `linkedin.py` and `applier.py` may need updating.
- Only **Easy Apply** jobs can be submitted. External applications are reported as `external` with the link.
- The ATS score is an estimate, not a real ATS result.
- The match % is the model's judgement; check it with `--dry-run` before relying on it.
- Runs are started manually; there is no scheduler.

---

## 19. Quick command reference

```bash
# setup (once)
cd ~/job-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env            # add ANTHROPIC_API_KEY

# each time
cd ~/job-agent && source .venv/bin/activate
python -m job_agent run --dry-run --max-jobs 3   # test
python -m job_agent run --max-jobs 5             # apply (asks y/N each time)
python -m job_agent history                     # view outcomes (does not need API credentials)

# tests
python -m pytest tests -q

# reset
rm data/seen_jobs.json          # re-evaluate jobs
rm -rf browser_profile          # log in again
```
