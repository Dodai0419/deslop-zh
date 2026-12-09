"""Benchmark deslop-zh against running the two original tools. Standard library only, < 60 s.

  python bench/bench.py

Rows (min-median of 5 runs, same input for both sides):
  1. the demo report from the command line, cold: the originals need two processes
     (scan.py, then academic_audit.py --original); deslop-zh does both in one.
  The warm in-process scan is not a row: it measured the same as upstream (re caches the patterns).
Exit 3 = NOISY MACHINE (A/A spread > 15% three times).
"""
import contextlib
import importlib.util
import io
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import deslop_zh  # noqa: E402

spec = importlib.util.spec_from_file_location("ref_scan", ROOT / "bench" / "reference_scan.py")
ref_scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref_scan)
ref_scan.HERE = ROOT / "data"  # the original reads patterns.json next to itself

RUNS = 5
REPORT = ROOT / "examples" / "gpt-report.md"
ORIG = ROOT / "examples" / "original.md"
BIG = REPORT.read_text(encoding="utf-8") * 12


def times(fn, runs=RUNS):
    out = []
    for _ in range(runs):
        t = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t)
    return min(out), statistics.median(out)


def ref_scan_call(path):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ref_scan.main(["scan.py", str(path)])
    return buf.getvalue()


def ms(t):
    return f"{t * 1000:,.1f} ms" if t < 0.1 else f"{t * 1000:,.0f} ms"


def main():
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        big = Path(d, "big.md")
        big.write_text(BIG, encoding="utf-8")
        assert ref_scan_call(big) == deslop_zh.scan_report(big.read_text(encoding="utf-8"))[0], "outputs differ"

        for attempt in range(3):
            a = times(lambda: ref_scan_call(big))[0]
            b = times(lambda: ref_scan_call(big))[0]
            spread = abs(a - b) / min(a, b)
            print(f"A/A check (original scan vs itself, warm, min of {RUNS}): spread {spread:.1%}")
            if spread <= 0.15:
                break
            time.sleep(2)
        else:
            print("NOISY MACHINE: re-run later")
            sys.exit(3)

        tools = Path(d, "orig")
        tools.mkdir()
        shutil.copy(ROOT / "bench" / "reference_scan.py", tools / "scan.py")
        shutil.copy(ROOT / "bench" / "reference_academic_audit.py", tools / "academic_audit.py")
        shutil.copy(ROOT / "data" / "patterns.json", tools / "patterns.json")
        py = [sys.executable, "-X", "utf8"]

        def originals():
            subprocess.run(py + [str(tools / "scan.py"), str(REPORT)], capture_output=True, check=True)
            subprocess.run(py + [str(tools / "academic_audit.py"), "--revised", str(REPORT), "--original", str(ORIG)],
                           capture_output=True, check=True)

        ours = lambda: subprocess.run(py + [str(ROOT / "deslop_zh.py"), str(REPORT), "--original", str(ORIG)],
                                      capture_output=True, check=True)
        o, n = times(originals), times(ours)
        print(f"| demo report from the CLI, cold (originals: 2 processes) | {ms(o[0])}-{ms(o[1])} | {ms(n[0])}-{ms(n[1])} | {o[0] / n[0]:.1f}x faster |")
    print(f"(min-median of {RUNS} runs; Python {sys.version.split()[0]}; total bench time {time.perf_counter() - t0:.0f} s)")


if __name__ == "__main__":
    main()
