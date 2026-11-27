from __future__ import annotations

import argparse

from .agent import run
from .config import load_settings


def main() -> None:
    parser = argparse.ArgumentParser(prog="job_agent", description="LinkedIn job search, CV tailoring and apply agent")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="Run the full pipeline")
    run_p.add_argument("--dry-run", action="store_true", help="Search, match and build CVs but do not apply")
    run_p.add_argument("--max-jobs", type=int, help="Override MAX_JOBS_PER_RUN")
    args = parser.parse_args()

    settings = load_settings()
    if args.max_jobs:
        from dataclasses import replace

        settings = replace(settings, max_jobs_per_run=args.max_jobs)
    run_dir = run(settings, dry_run=args.dry_run)
    print(f"\nDone. Results: {run_dir}")


if __name__ == "__main__":
    main()
