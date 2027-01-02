import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import collect_logs  # noqa: E402
import plan  # noqa: E402
import to_bench  # noqa: E402

REPOSITORY = "acme-dev/pipeline-lab"
IDS = ["ios-sig-01", "and-res-04"]
STEP = to_bench.STEP_COMMAND


def raw_log(step_lines, command=STEP, extra_before=()):
    """A job log shaped like the ones the GitHub API returns."""
    lines = [
        "Current runner version: '2.338.2'",
        *extra_before,
        f"##[group]Run {command}",
        f"\x1b[36;1m{command}\x1b[0m",
        "shell: /usr/bin/bash -e {0}",
        "##[endgroup]",
        *step_lines,
        "Post job cleanup.",
        "[command]/usr/bin/git config --global --add safe.directory "
        "/home/runner/work/pipeline-lab/pipeline-lab",
        "Cleaning up orphan processes",
    ]
    return "\ufeff" + "".join(f"2027-01-01T10:00:{i % 60:02d}.1234567Z {line}\r\n" for i, line in enumerate(lines))


def scenario(**changes):
    base = {
        "id": "ios-sig-01", "case": "case-03", "platform": "ios", "stage": "Archive",
        "category": "signing", "error_type": "provisioning_profile_not_found",
        "root_cause": "x", "ground_truth_rca": "y", "fix": {"type": "config", "description": "z"},
        "expect": "No profile for team", "downstream_skipped": ["Export IPA"],
    }
    base.update(changes)
    return base


def job(conclusion="failure", steps=None, name="case-03"):
    if steps is None:
        steps = [("Set up job", "success"), ("Set up project", "success"), ("Archive", "failure")]
    return {"name": name, "conclusion": conclusion, "status": "completed", "log": f"{name}.log",
            "steps": [{"name": n, "conclusion": c} for n, c in steps]}


def entry_for(step_lines, sc=None, jb=None, **log_options):
    return to_bench.build_entry(sc or scenario(), jb or job(), raw_log(step_lines, **log_options),
                                "42", REPOSITORY, IDS)


FAILING = [
    "Build description signature: 1",
    "\x1b[31merror: No profile for team 'ABCDE12345'\x1b[0m",
    "** ARCHIVE FAILED **",
    "##[error]Process completed with exit code 65.",
]


class CleaningTest(unittest.TestCase):
    def test_removes_bom_ansi_timestamps_and_repository_names(self):
        raw = ("\ufeff2027-01-01T10:00:00.1Z \x1b[32m==>\x1b[0m \x1b]0;title\x07Fetching\r\n"
               "2027-01-01T10:00:01.2Z /home/runner/work/pipeline-lab/pipeline-lab/a\r\n"
               "2027-01-01T10:00:02Z repository: Acme-Dev/pipeline-lab\r\n"
               "no timestamp: https://github.com/acme-dev/sdk.git\r\n"
               "2027-01-01T10:00:03.3Z 2027-01-01T10:00:03Z printed by a tool\r\n"
               "2027-01-01T10:00:04.4Z \r\n")
        self.assertEqual(to_bench.clean(raw, REPOSITORY).split("\n"), [
            "==> Fetching",
            "/home/runner/work/mobile-app/mobile-app/a",
            "repository: example-org/mobile-app",
            "no timestamp: https://github.com/example-org/sdk.git",
            "2027-01-01T10:00:03Z printed by a tool",
            "",
            "",
        ])

    def test_keeps_every_line_including_job_cleanup(self):
        raw = raw_log(FAILING)
        cleaned = to_bench.clean(raw, REPOSITORY)
        self.assertEqual(cleaned.count("\n"), raw.count("\n"))
        self.assertIn("Cleaning up orphan processes", cleaned)
        self.assertIn("Post job cleanup.", cleaned)


class StepTest(unittest.TestCase):
    def lines(self, raw):
        return to_bench.clean(raw, REPOSITORY).split("\n")

    def test_takes_only_the_failed_step(self):
        before = ['##[group]Run bash "$RUNNER_TEMP/previous.sh" 2>&1', "##[endgroup]", "earlier stage output"]
        output = to_bench.step_output(self.lines(raw_log(FAILING, extra_before=before)))
        self.assertEqual(output[0], "Build description signature: 1")
        self.assertEqual(output[-1], "##[error]Process completed with exit code 65.")
        self.assertEqual(len(output), 4)

    def test_stops_at_the_next_step(self):
        following = [*FAILING, "##[group]Run actions/cache@v4", "##[endgroup]", "later"]
        self.assertNotIn("later", to_bench.step_output(self.lines(raw_log(following))))

    def test_missing_step_is_rejected(self):
        with self.assertRaises(to_bench.Rejected):
            to_bench.step_output(self.lines(raw_log(FAILING, command="bash other.sh")))


class ExcerptTest(unittest.TestCase):
    def test_at_most_2000_characters_of_whole_lines_with_the_error(self):
        lines = [f"{i:04d} " + "x" * 95 for i in range(200)]
        for index in (0, 100, 199):
            chunk = to_bench.excerpt(lines, index)
            self.assertLessEqual(len(chunk), 2000)
            self.assertGreater(len(chunk), 1800)
            self.assertIn(lines[index], chunk.split("\n"))
            self.assertTrue(all(line in lines for line in chunk.split("\n")))

    def test_short_output_is_returned_whole(self):
        self.assertEqual(to_bench.excerpt(["a", "b", "c"], 1), "a\nb\nc")

    def test_exact_limit(self):
        self.assertEqual(to_bench.excerpt(["a" * 999, "b" * 1000], 1), "a" * 999 + "\n" + "b" * 1000)
        self.assertEqual(to_bench.excerpt(["a" * 1000, "b" * 1000], 1), "b" * 1000)

    def test_oversized_error_line_is_rejected(self):
        with self.assertRaises(to_bench.Rejected):
            to_bench.excerpt(["y" * 2001], 0)


class LeakTest(unittest.TestCase):
    def assert_leak(self, line):
        with self.assertRaisesRegex(to_bench.Rejected, "label leak"):
            entry_for([line, *FAILING])

    def test_scenario_id_and_script_path(self):
        self.assert_leak("running IOS-SIG-01")
        self.assert_leak("bash scripts/android/and-res-04.sh: line 3")

    def test_telltale_words(self):
        for line in ("/tmp/corrupt.jks", "token ghp_revokedToken000", "Fault injection", "fake.aab"):
            with self.subTest(line):
                self.assert_leak(line)

    def test_words_are_checked_in_the_full_log_too(self):
        with self.assertRaisesRegex(to_bench.Rejected, "label leak"):
            entry_for(FAILING, extra_before=["injected by setup"])

    def test_default_is_not_a_telltale_word(self):
        entry_for(["using the default keychain", *FAILING])

    def test_tool_messages_are_kept_and_reported(self):
        line = "  DEVELOCITY_INJECTION_CUSTOM_VALUE: gradle-actions"
        _, full_log, tool_lines = entry_for(FAILING, extra_before=[line])
        self.assertIn(line, full_log)
        self.assertEqual(tool_lines, [line.strip()])


class EntryTest(unittest.TestCase):
    def test_failure_entry(self):
        entry, full_log, _ = entry_for(FAILING)
        self.assertEqual(entry["id"], "fi-ios-sig-01")
        self.assertEqual(entry["metadata"]["job"], "mobile-ci")
        self.assertEqual(entry["metadata"]["build_number"], "42")
        self.assertEqual(entry["metadata"]["status"], "FAILURE")
        self.assertEqual(entry["exit_code"], 65)
        self.assertEqual(entry["error_message"], "error: No profile for team 'ABCDE12345'")
        self.assertEqual(entry["full_log"], "full_logs/fi-ios-sig-01.log")
        self.assertIn(entry["error_message"], entry["log_chunk"])
        self.assertNotIn("Post job cleanup.", entry["log_chunk"])
        self.assertNotIn("\x1b", full_log)

    def test_timeout(self):
        lines = ["waiting for the device",
                 "##[error]The action 'Archive' has timed out after 3 minutes."]
        entry, _, _ = entry_for(lines, sc=scenario(outcome="timeout", expect="has timed out after"))
        self.assertIsNone(entry["exit_code"])
        self.assertEqual(entry["metadata"]["status"], "FAILURE")
        with self.assertRaisesRegex(to_bench.Rejected, "ended with timeout"):
            entry_for(lines, sc=scenario(expect="waiting"))

    def test_cancellation(self):
        lines = ["> Task :app:compileDebugJavaWithJavac", "##[error]The operation was canceled."]
        cancelled = job("cancelled", [("Set up job", "success"), ("Archive", "cancelled"),
                                      ("Later", "skipped")])
        sc = scenario(outcome="cancelled", expect="The operation was canceled")
        entry, _, _ = entry_for(lines, sc=sc, jb=cancelled)
        self.assertIsNone(entry["exit_code"])
        self.assertEqual(entry["metadata"]["status"], "ABORTED")
        with self.assertRaisesRegex(to_bench.Rejected, "job conclusion"):
            entry_for(lines, sc=sc, jb=job("failure"))

    def test_preparation_failure_is_not_the_scenario(self):
        broken = job(steps=[("Set up project", "failure"), ("Archive", "skipped")])
        with self.assertRaisesRegex(to_bench.Rejected, "did not succeed"):
            entry_for(FAILING, jb=broken)

    def test_a_second_failed_step_is_rejected(self):
        twice = job(steps=[("Archive", "failure"), ("Post Run actions/checkout@v4", "failure")])
        with self.assertRaisesRegex(to_bench.Rejected, "did not succeed"):
            entry_for(FAILING, jb=twice)

    def test_expected_text_must_be_in_the_step(self):
        with self.assertRaisesRegex(to_bench.Rejected, "not found"):
            entry_for(["other output", "##[error]Process completed with exit code 1."],
                      extra_before=["No profile for team"])


class ConvertTest(unittest.TestCase):
    CONTROL = {"id": "ios-baseline", "case": "case-01", "platform": "ios", "stage": "Build",
               "category": "control", "expect": "BUILD SUCCEEDED", "downstream_skipped": []}

    def convert(self, control_conclusion, failure_lines, tmp):
        run = Path(tmp) / "run"
        run.mkdir()
        control = job(control_conclusion, [("Build", "success")], name="case-01")
        (run / "jobs.json").write_text(json.dumps(
            {"repository": REPOSITORY, "run_id": "42", "jobs": [control, job()]}))
        (run / "case-01.log").write_text(raw_log(["** BUILD SUCCEEDED **"]))
        (run / "case-03.log").write_text(raw_log(failure_lines))
        with redirect_stderr(StringIO()):
            return to_bench.convert([self.CONTROL, scenario()], run, Path(tmp) / "out")

    def test_writes_entries_and_full_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.convert("success", FAILING, tmp), 0)
            out = Path(tmp) / "out"
            entry = json.loads((out / "fault_injection.jsonl").read_text())
            self.assertIn("Cleaning up orphan processes", (out / entry["full_log"]).read_text())

    def test_rejected_scenario_is_not_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.convert("success", ["nothing useful"], tmp), 1)
            self.assertEqual((Path(tmp) / "out" / "fault_injection.jsonl").read_text(), "")

    def test_failed_control_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.convert("failure", FAILING, tmp), 1)
            self.assertFalse((Path(tmp) / "out").exists())


class PlanTest(unittest.TestCase):
    SCENARIOS = [
        {"id": "ios-a", "case": "case-02", "platform": "ios", "stage": "Archive", "previous_stage": "Build"},
        {"id": "ios-b", "case": "case-01", "platform": "ios", "stage": "Build"},
        {"id": "and-a", "case": "case-03", "platform": "android", "stage": "Build"},
    ]

    def test_matrix_holds_no_scenario_id(self):
        result = plan.matrices(self.SCENARIOS)
        self.assertEqual([e["case"] for e in result["ios"]], ["case-01", "case-02"])
        self.assertNotIn("ios-", json.dumps(result).replace('"ios":', ""))

    def test_only(self):
        result = plan.matrices(self.SCENARIOS, " and-a ,ios-a")
        self.assertEqual([e["case"] for e in result["ios"] + result["android"]], ["case-02", "case-03"])
        with self.assertRaises(ValueError):
            plan.matrices(self.SCENARIOS, "ios-z")

    def test_repository_scenarios_have_unique_cases(self):
        scenarios = json.loads((to_bench.ROOT / "scenarios.json").read_text())
        cases = [s["case"] for s in scenarios]
        self.assertEqual(len(cases), len(set(cases)))


class CollectTest(unittest.TestCase):
    def test_pages_through_jobs_and_saves_logs(self):
        def make(i, **changes):
            base = {"id": i, "name": f"case-{i:03d}", "status": "completed", "conclusion": "failure",
                    "steps": [{"number": 1, "name": "x", "status": "completed", "conclusion": "failure"}]}
            base.update(changes)
            return base

        jobs = [make(i) for i in range(1, 102)]
        jobs += [make(200, name="Collect logs", status="in_progress"), make(201, conclusion="skipped")]

        def get(path):
            if path.endswith("/logs"):
                return b"\x1b[32mlog\x1b[0m\n"
            page = int(path.rsplit("=", 1)[1])
            return json.dumps({"total_count": len(jobs), "jobs": jobs[(page - 1) * 100:page * 100]}).encode()

        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(StringIO()):
            self.assertEqual(collect_logs.collect(REPOSITORY, "7", Path(tmp), get), 0)
            summary = json.loads((Path(tmp) / "jobs.json").read_text())
            self.assertEqual(len([j for j in summary["jobs"] if j["log"]]), 101)
            self.assertEqual((Path(tmp) / "case-101.log").read_bytes(), b"\x1b[32mlog\x1b[0m\n")

    def test_empty_log_is_not_accepted(self):
        answers = iter([b"", b"", b"text"])
        with redirect_stderr(StringIO()):
            self.assertEqual(collect_logs.with_retry(lambda: next(answers), "x", delay=0), b"text")
            with self.assertRaises(RuntimeError):
                collect_logs.with_retry(lambda: b"", "x", attempts=2, delay=0)


if __name__ == "__main__":
    unittest.main()
