from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path


class Reporter:
    """Prints every step live and writes run.log, report.json and report.md."""

    def __init__(self, runs_dir: Path):
        self.run_dir = runs_dir / datetime.now().strftime("%Y%m%d-%H%M%S")
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.records: list[dict] = []
        self._step = 0
        self._log = logging.getLogger("job_agent")
        self._log.setLevel(logging.INFO)
        self._log.handlers.clear()
        fmt = logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S")
        for handler in (
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(self.run_dir / "run.log", encoding="utf-8"),
        ):
            handler.setFormatter(fmt)
            self._log.addHandler(handler)

    def step(self, title: str) -> None:
        self._step += 1
        self._log.info("[STEP %02d] %s", self._step, title)

    def info(self, msg: str) -> None:
        self._log.info("    %s", msg)

    def warn(self, msg: str) -> None:
        self._log.warning("    WARN: %s", msg)

    def error(self, msg: str) -> None:
        self._log.error("    ERROR: %s", msg)

    def exception(self, msg: str) -> None:
        self._log.exception("    ERROR: %s", msg)

    def job_dir(self, job_id: str) -> Path:
        path = self.run_dir / f"job_{job_id}"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def record(self, **fields) -> None:
        self.records.append(fields)

    def write_report(self) -> None:
        (self.run_dir / "report.json").write_text(json.dumps(self.records, indent=2), encoding="utf-8")
        counts: dict[str, int] = {}
        for r in self.records:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        lines = ["# Job agent run report", "", f"Jobs processed: {len(self.records)}", ""]
        lines += [f"- {status}: {n}" for status, n in sorted(counts.items())]
        lines += [
            "",
            "| Status | Recommendation | Match % | ATS | Company | Title | Note | Link |",
            "|---|---|---:|---:|---|---|---|---|",
        ]
        for r in self.records:
            lines.append(
                "| {status} | {recommendation} | {m} | {a} | {company} | {title} | {note} | {url} |".format(
                    status=_cell(r["status"]),
                    recommendation=_cell(r.get("recommendation", "")),
                    m=_cell(r.get("match_percent", "")),
                    a=_cell(r.get("ats_score", "")),
                    company=_cell(r.get("company", "")),
                    title=_cell(r.get("title", "")),
                    note=_cell(r.get("note", "")),
                    url=_cell(r.get("url", "")),
                )
            )
            if "jd_analysis" in r:
                _append_match_details(lines, r)
        (self.run_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.info(f"Report written to {self.run_dir / 'report.md'}")


def _cell(value) -> str:
    return str(value).replace("|", "/").replace("\n", " ").replace("\r", " ")


def _append_match_details(lines: list[str], record: dict) -> None:
    analysis = record["jd_analysis"]
    lines.extend(["", f"## {_cell(record.get('title', 'Job'))} - {_cell(record.get('company', ''))}", ""])
    job = analysis.get("job", {})
    experience = job.get("experience_required", {})
    minimum, maximum = experience.get("min"), experience.get("max")
    experience_text = "Not stated"
    if minimum is not None or maximum is not None:
        experience_text = f"{minimum if minimum is not None else 'Not stated'}-{maximum if maximum is not None else 'Not stated'} years"
    lines.extend(
        [
            f"- **Decision:** {_cell(record.get('recommendation', ''))} ({record.get('match_percent', '')}%)",
            f"- **Location / work mode:** {_cell(job.get('location', 'Unknown'))} / {_cell(job.get('remote_policy', 'Unknown'))}",
            f"- **Experience required:** {_cell(experience_text)}",
            f"- **Visa sponsorship:** {_cell(analysis.get('visa_sponsorship', 'Unknown'))}",
            f"- **Score breakdown:** {_cell(record.get('score_breakdown', {}))}",
            f"- **Mandatory requirements:** {_cell(', '.join(analysis.get('mandatory_requirements', [])) or 'None extracted')}",
            f"- **Preferred requirements:** {_cell(', '.join(analysis.get('preferred_requirements', [])) or 'None extracted')}",
            f"- **Matched keywords:** {_cell(', '.join(record.get('matched_keywords', [])) or 'None')}",
            f"- **Missing mandatory keywords:** {_cell(', '.join(record.get('missing_keywords', [])) or 'None')}",
            f"- **Transferable / related:** {_cell(', '.join(record.get('transferable_keywords', [])) or 'None')}",
        ]
    )
    evidence = record.get("matched_evidence", [])
    if evidence:
        lines.append("- **Evidence:** " + _cell("; ".join(
            f"{item['keyword']}: \"{item['evidence']}\"" for item in evidence
        )))
    reasons = record.get("reasons", [])
    if reasons:
        lines.append("- **Reasons:** " + _cell("; ".join(reasons)))
