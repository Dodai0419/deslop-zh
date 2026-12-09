"""Re-record tests/*_cases.jsonl from the two upstream repos (needs both clones).

  python tests/record_upstream.py <path-to-skitse/bu-dai-biao> <path-to-Dr-Lay/nsfc-humanizer>

Never edit the .jsonl files by hand: re-run this script.
Each case: {"tool", "args", "files": {name: text}, "stdin", "output", "exit"}; "{name}" in args
is replaced by the path of that file in a temp folder.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX = HERE.parent / "examples"
R = {p.stem: p.read_text(encoding="utf-8") for p in EX.glob("*.md")}
BIG = R["gpt-report"] * 25

SCAN = [
    (["{a}"], {"a": R["gpt-report"]}, ""), (["{a}", "--summary"], {"a": R["gpt-report"]}, ""),
    (["{a}"], {"a": R["clean-zh"]}, ""), (["{a}"], {"a": R["original"]}, ""),
    (["-"], {}, ""), (["-"], {}, "好，"), (["-"], {}, "你说得对。其实这个问题很好。\n好的，我们开始。"),
    (["-"], {}, "不是速度，而是信任。这就够了。他眨了眨眼——像在说今天的天气——然后走了。"),
    (["-"], {}, "代码 `闭环` 和\n```\n赋能 收据 链路\n```\n之外的闭环。"),
    (["-"], {}, "It's not speed. It's trust. Honestly, this matters. The verdict is load-bearing — really."),
    (["-"], {}, "不快、不稳、不省，所以重写。不建议、不一定、并不。"),
    (["-"], {}, "第一行\r\n随着时代的快速发展\r\n在当今社会背景下，未来可期。"),
    (["-"], {}, "😀 emoji 和 ünïcödé 混排：研究表明这不等于结论。"),
    (["-"], {}, "**结论：**这是加粗冒号小标题。一句话：做完了。要不要我继续？"),
    (["-"], {}, "最难的不是写代码，而是删代码。表面上是性能问题，本质上是设计问题。"),
    (["-"], {}, "把注意力还给用户。把复杂留给自己。打造极致无缝的体验。"),
    (["-"], {}, "本文旨在深入探讨检索系统，具有重要的理论意义，提供了新思路。"),
    (["-"], {}, "我会先核一下，再给你接上，然后落代码。必须确保显式调用。"),
    (["-"], {}, "plain english text with no tics at all, only words."),
    (["-"], {}, BIG), (["{a}", "--summary"], {"a": BIG}, ""),
    (["-", "--summary"], {}, "\n\n\n"),
    ([], {}, ""), (["no-such-file.md"], {}, ""),
]
AUDIT = [
    (["--revised", "{a}", "--original", "{b}"], {"a": R["gpt-report"], "b": R["original"]}, ""),
    (["--revised", "{a}"], {"a": R["gpt-report"]}, ""), (["--revised", "{a}"], {"a": R["clean-zh"]}, ""),
    (["--revised", "{a}"], {"a": R["original"]}, ""),
    (["--revised", "{a}", "--original", "{b}"], {"a": R["clean-zh"], "b": R["original"]}, ""),
    ([], {}, ""), ([], {}, "x"), (["--lang", "zh"], {}, "Only English here, but forced to zh."),
    (["--lang", "both"], {}, "综上所述，由此可见，这充分说明问题。\n\nIn recent years, delve into the tapestry. It is worth noting that this proves it."),
    (["--lang", "en"], {}, "Fig. 2 shows e.g. the result. Dr. Smith et al. agree. In order to fix it, we did it. We did it again. We did it once more. We did it."),
    ([], {}, "首先我们做了甲方面的工作，其次我们做了乙方面的工作，最后我们总结了经验。大量研究表明这有效。专家普遍认为可行。研究表明 [12] 也支持。"),
    ([], {}, "**一**、**二**、**三**、**四**、**五**、**六** 共六处加粗赋能抓手新范式。"),
    ([], {}, "Results improved by 12.5% (n=40) [1-3], see (Lee et al., 2021) -- and — dashes."),
    (["--revised", "{a}", "--original", "{b}"], {"a": "值为 1,000 和 3.14 [2]", "b": "值为 1,000 和 2.71 [2, 3] (Wang, 2020)"}, ""),
    ([], {}, "第一段。\r\n\r\n第二段，综上所述。\r\n\r\n第三段，总而言之。"),
    ([], {}, "😀 ünïcödé 混排 text with some English words to see how detection works out here."),
    (["--lang", "en"], {}, "Short. Short. Short. Short."),
    ([], {}, BIG),
    (["--revised", "{a}", "--original", "{b}"], {"a": BIG, "b": R["original"] * 25}, ""),
    (["--lang", "both"], {}, ""),
    (["--lang", "auto"], {}, "这是一个只有中文的段落，没有任何英文单词，用来测试语言检测。"),
    (["--revised", "no-such-file.md"], {}, ""),
]


def run(script, cases, tool, fh):
    for args, files, stdin in cases:
        with tempfile.TemporaryDirectory() as d:
            for k, v in files.items():
                Path(d, k + ".md").write_text(v, encoding="utf-8", newline="")
            real = [a.format(**{k: str(Path(d, k + ".md")) for k in files}) for a in args]
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(script), *real],
                               input=stdin.encode("utf-8"), capture_output=True)
        fh.write(json.dumps({"tool": tool, "args": args, "files": files, "stdin": stdin,
                             "output": r.stdout.decode("utf-8"), "exit": r.returncode}, ensure_ascii=False) + "\n")


def main(bdb, nsfc):
    with open(HERE / "upstream_cases.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        run(Path(bdb) / "scripts" / "scan.py", SCAN, "scan", fh)
        run(Path(nsfc) / "scripts" / "academic_audit.py", AUDIT, "audit", fh)
    print(f"recorded {len(SCAN)} scan + {len(AUDIT)} audit cases")


if __name__ == "__main__":
    main(*sys.argv[1:3])
