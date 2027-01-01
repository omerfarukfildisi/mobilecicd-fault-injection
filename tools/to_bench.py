#!/usr/bin/env python3
"""Convert a fault-injection run into MobileCICD-Bench JSONL entries.

Usage:
  git fetch origin logs && git worktree add /tmp/fi-logs origin/logs
  python3 tools/to_bench.py /tmp/fi-logs/runs/<run_id> > fault_injection.jsonl

Checks every scenario: controls must exit 0 and failures must exit non-zero
with the expected error text. Problems are reported on stderr and the
scenario is left out.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHUNK_BEFORE, CHUNK_AFTER, CHUNK_MAX = 25, 15, 4000
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def load_log(run_dir: Path, sid: str):
    log_path, rc_path = run_dir / f"{sid}.log", run_dir / f"{sid}.rc"
    if not log_path.exists() or not rc_path.exists():
        return None, None
    text = ANSI.sub("", log_path.read_text(errors="replace"))
    return text.splitlines(), int(rc_path.read_text().strip() or "0")


def excerpt(lines, idx):
    lo, hi = max(0, idx - CHUNK_BEFORE), min(len(lines), idx + CHUNK_AFTER)
    chunk = "\n".join(lines[lo:hi])
    return chunk[-CHUNK_MAX:]


def main() -> int:
    run_dir = Path(sys.argv[1])
    scenarios = json.loads((ROOT / "scenarios.json").read_text())
    ok = True
    for s in scenarios:
        lines, rc = load_log(run_dir, s["id"])
        if lines is None:
            print(f"MISSING  {s['id']}: no log in {run_dir}", file=sys.stderr)
            ok = False
            continue
        pattern = re.compile(s["expect"], re.IGNORECASE)
        hits = [i for i, line in enumerate(lines) if pattern.search(line)]
        if s["category"] == "control":
            good = rc == 0 and bool(hits)
            print(f"{'PASS' if good else 'FAIL'}     {s['id']}: control exit={rc}", file=sys.stderr)
            ok &= good
            continue
        if rc == 0 or not hits:
            print(f"FAIL     {s['id']}: exit={rc}, expected text found={bool(hits)}", file=sys.stderr)
            ok = False
            continue
        first = hits[0]
        print(f"PASS     {s['id']}: exit={rc}", file=sys.stderr)
        entry = {
            "id": f"fi-{s['id']}",
            "metadata": {
                "build_number": run_dir.name,
                "job": f"fault-injection/{s['id']}",
                "agent": "github-hosted-macos" if s["platform"] == "ios" else "github-hosted-ubuntu",
                "failed_stage": s["stage"],
                "error_type": s["error_type"],
                "platform": s["platform"],
                "status": "FAILURE",
                "trigger_type": "fault_injection",
                "source": "controlled_fault_injection",
            },
            "main_category": s["category"],
            "root_cause": s["root_cause"],
            "error_message": lines[first].strip()[:300],
            "exit_code": rc,
            "log_chunk": excerpt(lines, first),
            "downstream_skipped": s["downstream_skipped"],
            "rag_query": f"{s['platform']} {s['stage']} {s['error_type'].replace('_', ' ')}: {lines[first].strip()[:160]}",
            "ground_truth_rca": s["ground_truth_rca"],
            "fix": s["fix"],
        }
        print(json.dumps(entry, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
