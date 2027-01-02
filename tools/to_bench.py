#!/usr/bin/env python3
"""Convert a fault-injection run into MobileCICD-Bench JSONL entries.

Usage:
  git fetch origin logs && git worktree add /tmp/fi-logs origin/logs
  python3 tools/to_bench.py /tmp/fi-logs/runs/<run_id>

Writes fault_injection.jsonl and full_logs/<entry id>.log. An entry is written
only if all of these hold, otherwise the script exits with status 1:

  * every control job succeeded (if one did not, nothing at all is written),
  * the scenario's own step is the only step that did not succeed,
  * the job ended the expected way (failure, timeout or cancelled),
  * the expected error text is in that step's output,
  * neither the log excerpt, the full log nor metadata.job names a scenario or
    contains a word that gives the injection away.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOB_NAME = "mobile-ci"
NEUTRAL_OWNER, NEUTRAL_REPO = "example-org", "mobile-app"
STEP_COMMAND = 'bash "$RUNNER_TEMP/step.sh" 2>&1'
CHUNK_MAX = 2000

ANSI = re.compile(
    r"\x1b(?:\[[0-?]*[ -/]*[@-~]"          # CSI sequences (colours, cursor)
    r"|\][^\x07\x1b]*(?:\x07|\x1b\\)"      # OSC sequences (titles, links)
    r"|[ -/]*[0-~])"                       # other escapes
)
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z ?")
TIMED_OUT = re.compile(r"^##\[error\]The action '.*' has timed out after \d+ minutes?\.")
CANCELLED = "##[error]The operation was canceled."
EXIT_CODE = re.compile(r"^##\[error\]Process completed with exit code (\d+)\.")

TELLTALE = re.compile(r"(?<![a-z])(?:fault|inject|revoked|corrupt|fake)", re.IGNORECASE)
# Lines that the tools print on their own and that happen to contain such a
# word. They are kept and reported.
TOOL_MESSAGES = [
    re.compile(r"DEVELOCITY_INJECTION_|gradle-actions\.inject-develocity"),  # gradle/actions
]


class Rejected(Exception):
    """A scenario that did not behave as expected."""


def clean(raw: str, repository: str) -> str:
    """Drop BOMs, ANSI codes and line timestamps and neutralise the repository.

    No line is added or removed.
    """
    lines = []
    for line in raw.replace("\ufeff", "").split("\n"):
        line = line[:-1] if line.endswith("\r") else line
        lines.append(TIMESTAMP.sub("", ANSI.sub("", line), count=1))
    text = "\n".join(lines)
    owner, name = repository.split("/")
    for old, new in ((repository, f"{NEUTRAL_OWNER}/{NEUTRAL_REPO}"),
                     (name, NEUTRAL_REPO), (owner, NEUTRAL_OWNER)):
        text = re.sub(re.escape(old), new, text, flags=re.IGNORECASE)
    return text


def step_output(lines, command=STEP_COMMAND):
    """Output lines of the one step that ran `command`, without its header."""
    header = f"##[group]Run {command}"
    starts = [i for i, line in enumerate(lines) if line == header]
    if len(starts) != 1:
        raise Rejected(f"expected one '{header}' line, found {len(starts)}")
    try:
        begin = lines.index("##[endgroup]", starts[0]) + 1
    except ValueError:
        raise Rejected("step header is not closed") from None
    end = begin
    while end < len(lines) and not (
        lines[end].startswith("##[group]Run ")
        or lines[end] in ("Post job cleanup.", "Cleaning up orphan processes")
    ):
        end += 1
    output = lines[begin:end]
    while output and not output[-1]:
        output.pop()
    return output


def outcome_of(output) -> str:
    if any(TIMED_OUT.match(line) for line in output):
        return "timeout"
    if CANCELLED in output:
        return "cancelled"
    return "failure"


def exit_code_of(output):
    codes = [int(m.group(1)) for m in map(EXIT_CODE.match, output) if m]
    return codes[-1] if codes else None


def excerpt(lines, index: int, limit: int = CHUNK_MAX) -> str:
    """At most `limit` characters of whole lines around lines[index]."""
    size = len(lines[index])
    if size > limit:
        raise Rejected(f"the error line is longer than {limit} characters")
    low = high = index
    up = down = True
    while up or down:
        for _ in range(2):  # favour what led up to the error
            if up and low > 0 and size + len(lines[low - 1]) + 1 <= limit:
                low -= 1
                size += len(lines[low]) + 1
            else:
                up = False
        if down and high + 1 < len(lines) and size + len(lines[high + 1]) + 1 <= limit:
            high += 1
            size += len(lines[high]) + 1
        else:
            down = False
    return "\n".join(lines[low:high + 1])


def leaks(text: str, scenario_ids):
    """Return (problems, tool lines with a telltale word)."""
    problems, tool_lines = [], []
    ids = re.compile("|".join(map(re.escape, sorted(scenario_ids))), re.IGNORECASE)
    for line in text.split("\n"):
        if ids.search(line):
            problems.append(f"scenario id: {line.strip()[:160]}")
        if re.search(r"scripts/(?:ios|android)/(?:ios|and)-", line):
            problems.append(f"scenario script path: {line.strip()[:160]}")
        if TELLTALE.search(line):
            if any(pattern.search(line) for pattern in TOOL_MESSAGES):
                tool_lines.append(line.strip())
            else:
                problems.append(f"telltale word: {line.strip()[:160]}")
    return problems, tool_lines


def check_job(scenario, job):
    """Check job and step results from jobs.json."""
    outcome = scenario.get("outcome", "failure")
    wanted = "cancelled" if outcome == "cancelled" else "failure"
    if job["conclusion"] != wanted:
        raise Rejected(f"job conclusion is {job['conclusion']}, expected {wanted}")
    unsuccessful = [s["name"] for s in job["steps"] if s["conclusion"] not in ("success", "skipped")]
    if unsuccessful != [scenario["stage"]]:
        raise Rejected(f"steps that did not succeed: {unsuccessful}, expected only {scenario['stage']!r}")


def expected_line(scenario, output) -> int:
    pattern = re.compile(scenario["expect"], re.IGNORECASE)
    for i, line in enumerate(output):
        if pattern.search(line):
            return i
    raise Rejected("expected error text not found in the step output")


def build_entry(scenario, job, raw_log: str, run_id: str, repository: str, scenario_ids):
    """Return (entry, full log, tool lines) or raise Rejected."""
    check_job(scenario, job)
    full_log = clean(raw_log, repository)
    output = step_output(full_log.split("\n"))
    observed, wanted = outcome_of(output), scenario.get("outcome", "failure")
    if observed != wanted:
        raise Rejected(f"the step ended with {observed}, expected {wanted}")
    index = expected_line(scenario, output)
    chunk = excerpt(output, index)
    problems, tool_lines = leaks("\n".join([chunk, full_log, JOB_NAME]), scenario_ids)
    if problems:
        raise Rejected("label leak: " + "; ".join(dict.fromkeys(problems)))
    message = output[index].strip()
    entry_id = f"fi-{scenario['id']}"
    entry = {
        "id": entry_id,
        "metadata": {
            "build_number": run_id,
            "job": JOB_NAME,
            "agent": "github-hosted-macos" if scenario["platform"] == "ios" else "github-hosted-ubuntu",
            "failed_stage": scenario["stage"],
            "error_type": scenario["error_type"],
            "platform": scenario["platform"],
            "status": "ABORTED" if wanted == "cancelled" else "FAILURE",
            "trigger_type": "fault_injection",
            "source": "controlled_fault_injection",
        },
        "main_category": scenario["category"],
        "root_cause": scenario["root_cause"],
        "error_message": message[:300],
        "exit_code": exit_code_of(output),
        "log_chunk": chunk,
        "full_log": f"full_logs/{entry_id}.log",
        "downstream_skipped": scenario["downstream_skipped"],
        "rag_query": f"{scenario['platform']} {scenario['stage']} "
                     f"{scenario['error_type'].replace('_', ' ')}: {message[:160]}",
        "ground_truth_rca": scenario["ground_truth_rca"],
        "fix": scenario["fix"],
    }
    return entry, full_log, list(dict.fromkeys(tool_lines))


def check_control(scenario, job, raw_log: str, repository: str):
    if job["conclusion"] != "success":
        raise Rejected(f"control job conclusion is {job['conclusion']}")
    expected_line(scenario, step_output(clean(raw_log, repository).split("\n")))


def convert(scenarios, run_dir: Path, out_dir: Path, only=()) -> int:
    run = json.loads((run_dir / "jobs.json").read_text())
    jobs = {job["name"]: job for job in run["jobs"]}
    ids = [s["id"] for s in scenarios]
    unknown = set(only) - set(ids)
    if unknown:
        print(f"unknown scenario ids: {', '.join(sorted(unknown))}", file=sys.stderr)
        return 1
    selected = [s for s in scenarios if not only or s["id"] in only]

    def load(scenario):
        job = jobs.get(scenario["case"])
        if job is None or not job.get("log"):
            raise Rejected(f"no log for {scenario['case']} in {run_dir}")
        return job, (run_dir / job["log"]).read_text(encoding="utf-8", errors="replace")

    controls_ok = True
    for s in (s for s in selected if s["category"] == "control"):
        try:
            job, raw = load(s)
            check_control(s, job, raw, run["repository"])
            print(f"PASS  {s['id']} ({s['case']}): control", file=sys.stderr)
        except Rejected as reason:
            print(f"FAIL  {s['id']} ({s['case']}): {reason}", file=sys.stderr)
            controls_ok = False
    if not controls_ok:
        print("A control failed: nothing was written.", file=sys.stderr)
        return 1

    entries, logs, tool_lines, failed = [], {}, {}, 0
    for s in (s for s in selected if s["category"] != "control"):
        try:
            job, raw = load(s)
            entry, full_log, tools = build_entry(s, job, raw, run["run_id"], run["repository"], ids)
        except Rejected as reason:
            print(f"FAIL  {s['id']} ({s['case']}): {reason}", file=sys.stderr)
            failed += 1
            continue
        entries.append(entry)
        logs[entry["id"]] = full_log
        for line in tools:
            tool_lines.setdefault(line, []).append(entry["id"])
        print(f"PASS  {s['id']} ({s['case']}): {entry['main_category']}, exit={entry['exit_code']}, "
              f"log_chunk={len(entry['log_chunk'])}, full_log={len(full_log)}", file=sys.stderr)

    log_dir = out_dir / "full_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    for old in log_dir.glob("*.log"):
        old.unlink()
    for entry_id, text in logs.items():
        (log_dir / f"{entry_id}.log").write_bytes(text.encode("utf-8"))
    (out_dir / "fault_injection.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8")
    for line, found in tool_lines.items():
        print(f"NOTE  tool message with a telltale word, kept in {len(found)} logs: {line}", file=sys.stderr)
    print(f"{len(entries)} entries written, {failed} rejected", file=sys.stderr)
    return 1 if failed else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT, help="output directory (default: repository root)")
    parser.add_argument("--only", default="", help="comma-separated scenario ids to convert")
    args = parser.parse_args(argv)
    scenarios = json.loads((ROOT / "scenarios.json").read_text())
    only = {part.strip() for part in args.only.split(",") if part.strip()}
    return convert(scenarios, args.run_dir, args.out, only)


if __name__ == "__main__":
    sys.exit(main())
