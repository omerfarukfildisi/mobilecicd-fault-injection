# MobileCICD fault injection

Controlled fault injection for iOS and Android CI pipelines on GitHub Actions. Each scenario breaks one signing or authentication step on purpose and keeps the real console output, so that under-represented failure categories in [MobileCICD-Bench](https://github.com/omerfarukfildisi/mobile-ci-rag-analyzer) can be covered with genuine pipeline logs.

The apps are minimal template projects (an iOS SwiftUI app generated with XcodeGen, an Android app with one activity). Their code plays no part in the failures.

## Scenarios

`scenarios.json` lists every scenario with its stage, category, root cause and fix. Two control runs (`ios-baseline`, `and-baseline`) build the untouched projects and must succeed, which shows that every failure comes from the injected fault.

| Category | iOS | Android |
| --- | --- | --- |
| signing | missing provisioning profile, automatic signing with provisioning updates disabled, App Store export without identity, P12 password mismatch | missing keystore, wrong store password, wrong key alias, wrong key password, corrupted keystore |
| authentication | private SPM package without credentials, private SPM package with revoked token, revoked App Store Connect API key | private Maven registry with revoked token, deleted Play service account key, git push with revoked token |

All credentials in this repository are fake or generated at run time.

## Running

Start the **Fault injection** workflow from the Actions tab, or push a branch whose name starts with `run/`. The optional `only` input takes comma-separated scenario ids; empty runs all of them.

```bash
gh workflow run fault-injection.yml --ref <branch> -f only=ios-sig-01,and-sig-01
```

Job logs must not reveal which scenario they belong to, so:

* jobs are named after the neutral `case` field of `scenarios.json`,
* `scripts/setup.sh` finds the scenario for a case, prepares it without printing anything and copies its step to `$RUNNER_TEMP/step.sh`, which every job runs with the same command,
* the job matrix is built from `scenarios.json` by `tools/plan.py`.

A scenario consists of `scripts/<platform>/<id>.sh` and optionally `<id>.prep.sh` (quiet preparation) and `<id>.previous.sh` (an earlier pipeline stage that stays visible in the log, named by `previous_stage`).

When the other jobs finish, the `collect` job downloads every job's full log through the GitHub API and commits it, unmodified, to the `logs` branch under `runs/<run_id>/`, together with `jobs.json` (job and step results).

## Converting to MobileCICD-Bench entries

```bash
git fetch origin logs
git worktree add /tmp/fi-logs origin/logs
python3 tools/to_bench.py /tmp/fi-logs/runs/<run_id>
```

This writes `fault_injection.jsonl` and `full_logs/<entry id>.log`, one entry per scenario, marked `"source": "controlled_fault_injection"`. Use `--only <ids>` and `--out <dir>` to convert a partial run.

A full log is the whole job log with byte order marks, ANSI codes and line timestamps removed and the repository owner and name replaced by `example-org/mobile-app`. `log_chunk` is at most 2000 characters of the failed step's output around the expected error line.

The script writes an entry only if the controls passed, the scenario's own step is the only one that did not succeed, the job ended as expected, the expected error text is in that step, and the excerpt, full log and job name contain no scenario id or giveaway word. Otherwise it exits with status 1.

```bash
python3 -m unittest discover -s tests
```
