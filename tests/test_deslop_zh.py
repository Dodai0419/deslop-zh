"""Replays recorded upstream behavior and checks the README, NOTICE and CLI contract.

Normalized fields: line endings only (cases were recorded on Windows, where print() writes CRLF;
CI runs on Linux). Cases listed in KNOWN-DIFFS.md (missing input files) expect our exit 2 instead
of upstream's traceback.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
KNOWN_DIFF_ARGS = [["no-such-file.md"], ["--revised", "no-such-file.md"]]


def run(args, stdin="", cwd=ROOT):
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "deslop_zh.py"), *args],
                       input=stdin.encode("utf-8"), capture_output=True, env=ENV, cwd=cwd)
    return r.stdout.decode("utf-8").replace("\r\n", "\n"), r.stderr.decode("utf-8"), r.returncode


class UpstreamParity(unittest.TestCase):
    def test_recorded_cases(self):
        rows = [json.loads(x) for x in (ROOT / "tests" / "upstream_cases.jsonl").read_text(encoding="utf-8").split("\n") if x]
        self.assertGreaterEqual(sum(r["tool"] == "scan" for r in rows), 20)
        self.assertGreaterEqual(sum(r["tool"] == "audit" for r in rows), 20)
        for row in rows:
            with tempfile.TemporaryDirectory() as d:
                for k, v in row["files"].items():
                    Path(d, k + ".md").write_text(v, encoding="utf-8", newline="")
                args = [a.format(**{k: str(Path(d, k + ".md")) for k in row["files"]}) for a in row["args"]]
                out, err, code = run([row["tool"], *args], row["stdin"], cwd=d)
            with self.subTest(tool=row["tool"], args=row["args"], stdin=row["stdin"][:30]):
                if row["args"] in KNOWN_DIFF_ARGS:
                    self.assertEqual((out, code), ("", 2))
                    self.assertEqual(len(err.strip().splitlines()), 1)
                else:
                    self.assertEqual(out, row["output"].replace("\r\n", "\n"))
                    self.assertEqual(code, row["exit"])
        print(f"\n{len(rows)}/{len(rows)} recorded cases match ({len(KNOWN_DIFF_ARGS)} known diffs)", file=sys.stderr)


class Cli(unittest.TestCase):
    def test_demo(self):
        out, _, code = run(["--demo"])
        self.assertEqual(code, 0)
        self.assertIn("most likely tics = gpt-codex", out)
        self.assertIn("Added numbers in revision   : ['35']", out)
        self.assertIn("numbers or citations changed", out)

    def test_combined_equals_both_tools(self):
        f = str(ROOT / "examples" / "gpt-report.md")
        both, _, _ = run([f])
        scan, _, _ = run(["scan", f])
        audit, _, _ = run(["audit", "--revised", f])
        self.assertIn(scan, both)
        self.assertIn(audit, both)

    def test_fail_over_gate(self):
        self.assertEqual(run(["examples/gpt-report.md", "--fail-over", "50"])[2], 1)
        self.assertEqual(run(["examples/clean-zh.md", "--fail-over", "50"])[2], 0)
        self.assertEqual(run(["examples/clean-zh.md", "--original", "examples/original.md", "--fail-over", "50"])[2], 1)

    def test_bad_input_exits_2_one_line(self):
        for args in (["nope.md"], ["examples/clean-zh.md", "--original", "nope.md"], []):
            _, err, code = run(args)
            with self.subTest(args=args):
                self.assertEqual(code, 2)
                self.assertNotIn("Traceback", err)
        with tempfile.TemporaryDirectory() as d:
            Path(d, "b.md").write_bytes(b"\xff\xfe\x00bad")
            _, err, code = run([str(Path(d, "b.md"))])
            self.assertEqual((code, len(err.strip().splitlines())), (2, 1))

    def test_readme_commands_run(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cmds = [ln.strip() for b in re.findall(r"```bash\n(.*?)```", readme, re.S)
                for ln in b.splitlines() if ln.strip().startswith("python ")]
        self.assertGreaterEqual(len(cmds), 4)
        for cmd in cmds:
            args = cmd.split()[2:]
            stdin = ""
            if "<" in args:
                i = args.index("<")
                stdin = (ROOT / args[i + 1]).read_text(encoding="utf-8")
                args = args[:i]
            expected = 1 if "--fail-over" in args and not any("clean-zh.md" in a for a in args) else 0
            with self.subTest(cmd=cmd):
                self.assertEqual(run(args, stdin)[2], expected)


class Packaging(unittest.TestCase):
    def test_notice_names_every_permissive_source(self):
        meta = ROOT / "META.json"
        sources = json.loads(meta.read_text(encoding="utf-8"))["sources"] if meta.exists() else [
            {"repo": "skitse/bu-dai-biao", "license": "MIT"}, {"repo": "Dr-Lay/nsfc-humanizer", "license": "MIT"}]
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
        for s in sources:
            if s["license"].split()[0] in {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"}:
                self.assertIn(s["repo"], notice)

    def test_manifests_parse(self):
        for p in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
                  ".codex-plugin/plugin.json", ".agents/plugins/marketplace.json"):
            json.loads((ROOT / p).read_text(encoding="utf-8"))
        self.assertTrue((ROOT / ".github/workflows/ci.yml").exists())


if __name__ == "__main__":
    unittest.main()
