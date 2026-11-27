from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str
    model: str
    instructions_dir: Path
    runs_dir: Path
    data_dir: Path
    browser_profile_dir: Path
    match_threshold: float
    ats_threshold: float
    ats_max_attempts: int
    max_jobs_per_run: int
    max_applications_per_run: int
    headless: bool


def _bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes")


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")
    return Settings(
        anthropic_api_key=api_key,
        model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5"),
        instructions_dir=ROOT / "instructions",
        runs_dir=ROOT / "runs",
        data_dir=ROOT / "data",
        browser_profile_dir=ROOT / "browser_profile",
        match_threshold=float(os.environ.get("MATCH_THRESHOLD", 60)),
        ats_threshold=float(os.environ.get("ATS_THRESHOLD", 85)),
        ats_max_attempts=int(os.environ.get("ATS_MAX_ATTEMPTS", 3)),
        max_jobs_per_run=int(os.environ.get("MAX_JOBS_PER_RUN", 25)),
        max_applications_per_run=int(os.environ.get("MAX_APPLICATIONS_PER_RUN", 10)),
        headless=_bool("HEADLESS", False),
    )
