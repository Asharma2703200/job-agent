from __future__ import annotations

import argparse

from .agent import run
from .config import ROOT, load_settings
from .tracking import JobTracker


def main() -> None:
    parser = argparse.ArgumentParser(prog="job_agent", description="LinkedIn job search, CV tailoring and apply agent")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="Run the full pipeline")
    run_p.add_argument("--dry-run", action="store_true", help="Search, match and build CVs but do not apply")
    run_p.add_argument("--max-jobs", type=int, help="Override MAX_JOBS_PER_RUN")
    history_p = sub.add_parser("history", help="Show recent job evaluations and application outcomes")
    history_p.add_argument("--limit", type=int, default=20, help="Maximum number of records to show")
    history_p.add_argument("--status", help="Only show records with this status")
    args = parser.parse_args()

    if args.command == "history":
        tracker = JobTracker(ROOT / "data" / "job_tracker.sqlite3")
        try:
            records = tracker.history(args.limit, args.status)
        finally:
            tracker.close()
        if not records:
            print("No matching job history.")
            return
        print("Processed at | Match | ATS | Status | Company - Title | Link")
        for record in records:
            match = record["match_percent"]
            ats = record["ats_score"]
            match_text = f"{match:.1f}%" if match is not None else "-"
            ats_text = f"{ats:.1f}%" if ats is not None else "-"
            print(
                f"{record['processed_at'][:19]} | "
                f"{match_text} | {ats_text} | "
                f"{record['status']} | {record['company']} - {record['title']} | {record['url']}"
            )
        return

    settings = load_settings()
    if args.max_jobs:
        from dataclasses import replace

        settings = replace(settings, max_jobs_per_run=args.max_jobs)
    run_dir = run(settings, dry_run=args.dry_run)
    print(f"\nDone. Results: {run_dir}")


if __name__ == "__main__":
    main()
