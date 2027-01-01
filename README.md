# MobileCICD fault injection

Controlled fault injection for iOS and Android CI pipelines on GitHub Actions. Each scenario breaks one signing or authentication step on purpose and keeps the real console output, so that under-represented failure categories in [MobileCICD-Bench](https://github.com/omerfarukfildisi/mobile-ci-rag-analyzer) can be covered with genuine pipeline logs.

The apps are minimal template projects (an iOS SwiftUI app generated with XcodeGen, an Android app with one activity). Their code plays no part in the failures.

## Scenarios

`scenarios.json` lists every scenario with its stage, category, root cause and fix. Two control runs (`ios-baseline`, `and-baseline`) build the untouched projects and must succeed, which shows that every failure comes from the injected fault.

| Category | iOS | Android |
| --- | --- | --- |
| signing | missing provisioning profile, automatic signing without account, App Store export without identity, P12 password mismatch | missing keystore, wrong store password, wrong key alias, wrong key password, corrupted keystore |
| authentication | private SPM package without credentials, private SPM package with revoked token, revoked App Store Connect API key | private Maven registry with revoked token, private Maven registry without credentials, deleted Play service account key, git push with revoked token |

All credentials in this repository are fake or generated at run time.

## Running

Start the **Fault injection** workflow from the Actions tab, or push a branch whose name starts with `run/`. When the jobs finish, the `collect` job commits every scenario's log and exit code to the `logs` branch under `runs/<run_id>/`.

## Converting to MobileCICD-Bench entries

```bash
git fetch origin logs
git worktree add /tmp/fi-logs origin/logs
python3 tools/to_bench.py /tmp/fi-logs/runs/<run_id> > fault_injection.jsonl
```

The script checks that controls pass and that each scenario failed with its expected error, and writes one JSONL entry per scenario, marked `"source": "controlled_fault_injection"`.
