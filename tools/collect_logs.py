#!/usr/bin/env python3
"""Download the full log of every finished job of this workflow run.

Writes <out>/<job name>.log (raw, as the API returns it) and <out>/jobs.json
with job and step results. Runs inside GitHub Actions and needs GITHUB_TOKEN
(actions: read), GITHUB_REPOSITORY and GITHUB_RUN_ID.

curl is used instead of gh because gh refuses to print logs that contain
terminal escape sequences unless told to.

Usage: python3 tools/collect_logs.py <out-dir>
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

API = "https://api.github.com"
PER_PAGE = 100
ATTEMPTS, DELAY = 12, 10


def fetch(path: str) -> bytes:
    """GET an API path, following redirects. Raises on HTTP errors."""
    with tempfile.NamedTemporaryFile() as body:
        subprocess.run(
            ["curl", "-sS", "--fail", "-L", "--max-time", "120",
             "-H", f"Authorization: Bearer {os.environ['GITHUB_TOKEN']}",
             "-H", "Accept: application/vnd.github+json",
             "-o", body.name, API + path],
            check=True,
        )
        return Path(body.name).read_bytes()


def with_retry(action, what: str, attempts=ATTEMPTS, delay=DELAY):
    """Call action until it returns a non-empty result."""
    for attempt in range(1, attempts + 1):
        try:
            result = action()
            if result:
                return result
            problem = "empty response"
        except subprocess.CalledProcessError as error:
            problem = f"curl exit {error.returncode}"
        print(f"{what}: {problem} (attempt {attempt}/{attempts})", file=sys.stderr)
        if attempt < attempts:
            time.sleep(delay)
    raise RuntimeError(f"{what}: gave up after {attempts} attempts")


def list_jobs(repo: str, run_id: str, get=fetch):
    """All jobs of the latest attempt, across pages."""
    jobs, page = [], 1
    while True:
        path = f"/repos/{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page={PER_PAGE}&page={page}"
        data = with_retry(lambda: json.loads(get(path)), f"job list page {page}")
        jobs += data["jobs"]
        if not data["jobs"] or len(jobs) >= data["total_count"]:
            return jobs
        page += 1


def log_name(job_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", job_name.lower()).strip("-") + ".log"


def collect(repo: str, run_id: str, out: Path, get=fetch) -> int:
    out.mkdir(parents=True, exist_ok=True)
    records, failed = [], 0
    for job in list_jobs(repo, run_id, get):
        # The collecting job itself is still running. Skipped jobs and jobs that
        # were cancelled before their first step have no log.
        if job["status"] != "completed":
            continue
        record = {key: job.get(key) for key in
                  ("id", "name", "status", "conclusion", "run_attempt", "started_at", "completed_at")}
        record["steps"] = [{key: step.get(key) for key in ("number", "name", "status", "conclusion")}
                           for step in job.get("steps", [])]
        record["log"] = None
        if job["conclusion"] != "skipped" and record["steps"]:
            try:
                body = with_retry(lambda: get(f"/repos/{repo}/actions/jobs/{job['id']}/logs"),
                                  f"log of job {job['name']}")
                record["log"] = log_name(job["name"])
                (out / record["log"]).write_bytes(body)
            except RuntimeError as error:
                print(error, file=sys.stderr)
                failed += 1
        records.append(record)
    summary = {"repository": repo, "run_id": str(run_id), "jobs": records}
    (out / "jobs.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{sum(1 for r in records if r['log'])} logs, {failed} missing")
    return 1 if failed else 0


def main() -> int:
    return collect(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"], Path(sys.argv[1]))


if __name__ == "__main__":
    sys.exit(main())
