#!/usr/bin/env python3
"""Print the iOS and Android job matrices built from scenarios.json.

The ONLY environment variable (comma-separated scenario ids) limits the run;
empty means every scenario. A matrix entry holds nothing that identifies the
scenario, because Android jobs print their matrix values into the log.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def matrices(scenarios, only=""):
    wanted = {part.strip() for part in only.split(",") if part.strip()}
    unknown = wanted - {s["id"] for s in scenarios}
    if unknown:
        raise ValueError(f"unknown scenario ids: {', '.join(sorted(unknown))}")
    out = {"ios": [], "android": []}
    for s in sorted(scenarios, key=lambda s: s["case"]):
        if wanted and s["id"] not in wanted:
            continue
        entry = {"case": s["case"], "stage": s["stage"]}
        if s.get("previous_stage"):
            entry["previous_stage"] = s["previous_stage"]
        out[s["platform"]].append(entry)
    return out


def main() -> int:
    scenarios = json.loads((ROOT / "scenarios.json").read_text())
    try:
        result = matrices(scenarios, os.environ.get("ONLY", ""))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    for platform, entries in result.items():
        print(f"{platform}={json.dumps(entries, separators=(',', ':'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
