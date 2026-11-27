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
        lines += ["", "| Status | Match % | ATS | Company | Title | Note | Link |", "|---|---|---|---|---|---|---|"]
        for r in self.records:
            lines.append(
                "| {status} | {m} | {a} | {company} | {title} | {note} | {url} |".format(
                    status=r["status"],
                    m=r.get("match_percent", ""),
                    a=r.get("ats_score", ""),
                    company=r.get("company", ""),
                    title=r.get("title", ""),
                    note=str(r.get("note", "")).replace("|", "/").replace("\n", " "),
                    url=r.get("url", ""),
                )
            )
        (self.run_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.info(f"Report written to {self.run_dir / 'report.md'}")
