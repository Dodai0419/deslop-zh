#!/usr/bin/env python3
"""deslop-zh: find AI tone in Chinese (and English) drafts, per model, in one pass.

  python deslop_zh.py draft.md                    # model tics + academic audit
  python deslop_zh.py draft.md --original old.md  # also diff numbers and citations
  python deslop_zh.py scan draft.md [--summary]   # only the per-model tic scan
  python deslop_zh.py audit --revised draft.md    # only the academic audit
  cat draft.md | python deslop_zh.py -

Tic scan: skitse/bu-dai-biao scripts/scan.py (MIT), same output.
Audit:    Dr-Lay/nsfc-humanizer scripts/academic_audit.py (MIT), same output.
Standard library only. A rewrite aid, not an AI detector.
"""
import argparse
import json
import re
import sys
from bisect import bisect_right
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ per-model tic scan (bu-dai-biao)

SCAN_DOC = """按模型扫描中文文本里的 AI 口癖。

用法：
    python3 scripts/scan.py 文件.txt            # 汇总 + 每条命中
    python3 scripts/scan.py 文件.txt --summary  # 只看汇总
    cat 文件.txt | python3 scripts/scan.py -

输出每个模型的加权命中密度（每千字），以及每条命中的行号和上下文。
这是改写辅助工具，不是 AI 检测器：分数高只说明某个模型的口癖多，不说明文本是谁写的。
"""
_PATTERNS = None


def load_patterns():
    global _PATTERNS
    if _PATTERNS is None:
        data = json.loads((HERE / "data" / "patterns.json").read_text(encoding="utf-8"))
        data.pop("_note", None)
        for group in data.values():
            for p in group:
                p["rx"] = re.compile(p["re"], re.M)
        _PATTERNS = data
    return _PATTERNS


def strip_code(text):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def scan_report(text, summary_only=False):
    """Returns (report text, {model: density}) exactly as bu-dai-biao's scan.py prints it."""
    text = strip_code(text)
    n_cjk = len(re.findall(r"[一-鿿]", text))
    n_en = len(re.findall(r"[A-Za-z]+", text))
    n_units = (n_cjk + int(n_en * 1.5)) or 1  # one English word counts as 1.5 Chinese characters
    starts, pos = [], 0
    for ln in text.splitlines():
        starts.append(pos)
        pos += len(ln) + 1

    def line_of(i):  # upstream's hand-written binary search, clamped the same way
        return max(1, bisect_right(starts, i)) if starts else 1

    results = {}
    for model, group in load_patterns().items():
        hits, score = [], 0
        for p in group:
            for m in p["rx"].finditer(text):
                hits.append((p["id"], line_of(m.start()), m.group(0), p["hint"], m.start(), m.end()))
                score += p["weight"]
        results[model] = (score / n_units * 1000, hits)

    out = [f"汉字数：{n_cjk}  英文词数：{n_en}", "模型        加权密度(每千字)  命中数"]
    for model, (dens, hits) in sorted(results.items(), key=lambda x: -x[1][0]):
        out.append(f"{model:<12}{dens:>14.1f}{len(hits):>8}")
    if not summary_only:
        for model, (dens, hits) in results.items():
            if not hits:
                continue
            out.append(f"\n== {model}（对照 references/{model}.md）")
            hits.sort(key=lambda h: (h[0], h[4]))
            for pid, ln, word, hint, s, e in hits:
                ctx = text[max(0, s - 15):e + 15].replace("\n", " ")
                out.append(f"  [{pid}] 第{ln}行 「{word}」 {hint}  …{ctx}…")
    return "\n".join(out) + "\n", {m: d for m, (d, _) in results.items()}

# ------------------------------------------------------------------ academic audit (nsfc-humanizer)

EN_CANDIDATES = [(re.compile(p, re.I), c) for p, c in [
    (r"\bdelv(?:e|es|ed|ing)\b", "AI vocabulary"), (r"\btapestry\b", "AI vocabulary"),
    (r"\btestament\b", "AI vocabulary"), (r"\bpivotal\b", "AI vocabulary / hype"),
    (r"\bmultifaceted\b", "AI vocabulary"), (r"\bintrica(?:te|cies|cy)\b", "AI vocabulary"),
    (r"\bunderscor(?:e|es|ed|ing)\b", "AI vocabulary"), (r"\bshowcas(?:e|es|ed|ing)\b", "AI vocabulary"),
    (r"\bfoster(?:s|ed|ing)?\b", "AI vocabulary"), (r"\bgroundbreaking\b", "Significance hype"),
    (r"\bparadigm shift\b", "Significance hype"), (r"\bpaves? the way\b", "Significance hype"),
    (r"\bsheds? (?:new )?light on\b", "Significance hype"), (r"\bof paramount importance\b", "Significance hype"),
    (r"\bbridges? the gap\b", "Significance hype"), (r"\b(?:serves?|served|serving) as\b", "Copula avoidance"),
    (r",\s+(?:highlighting|underscoring|emphasizing|reflecting)\b", "Superficial -ing tail"),
    (r"\bIn recent years\b", "Formulaic opener"), (r"\bWith the rapid development of\b", "Formulaic opener"),
    (r"\bIt is worth noting that\b", "Filler"), (r"\bIn order to\b", "Wordy filler"),
    (r"\bDue to the fact that\b", "Wordy filler"),
    (r"\b(?:prove|proves|proved|guarantee|guarantees)\b", "Potential over-claiming verb"),
    (r"\b(?:markedly|remarkably|strikingly|dramatically|profoundly)\b", "Intensifier cluster check"),
]]
ZH_AI_WORDS = ["赋能", "抓手", "新范式", "至关重要", "尤为值得关注", "深刻剖析",
               "夯实基础", "奠定坚实基础", "开辟新道路", "开辟了新视野", "提供了全新思路",
               "凸显了", "彰显了", "不容忽视", "不言而喻", "毫无疑问", "填补了空白"]
ZH_CLOSER_CLICHES = ["综上所述", "由此可见", "此案例印证了", "此案例揭示了", "总而言之",
                     "这充分说明", "这提示我们", "具有广阔的应用前景", "具有重要的理论意义和临床应用价值"]
ZH_VAGUE_ATTR = [re.compile(p) for p in (r"(?:大量|众多|许多|多项)?研究表明(?!\s*[\[\(（\d])",
                                         r"(?:业内|领域内)?专家(?:普遍)?认为", r"学术界(?:普遍)?公认")]
ZH_TRIAD_RE = re.compile(r"首先[^。！？\n]{2,80}其次[^。！？\n]{2,80}(?:再次|最后|此外)")
NUM_RE = re.compile(r"(?<![A-Za-z_])\d+(?:[.,]\d+)?%?")
CITE_RE = re.compile(r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]|\([A-Z][A-Za-z-]+(?:\s+et\s+al\.)?,?\s*\d{4}[a-z]?\)")
WORD_RE = re.compile(r"\b[\w'-]+\b")
OPENER_RE = re.compile(r"^[A-Za-z]+")


def detect_lang(text):
    zh = len(re.findall(r"[一-鿿]", text))
    en = len(re.findall(r"[A-Za-z]", text))
    if zh > 20 and en > 60:
        return "both"
    return "zh" if zh >= max(10, en // 3) else "en"


def split_paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n+", text.strip()) if p.strip()]


def split_en_sentences(para):
    cleaned = re.sub(r"\b(?:e\.g|i\.e|et al|vs|Fig|Figs|Ref|No|Dr|Prof)\.", lambda m: m.group(0).replace(".", "§"), para)
    return [s.replace("§", ".").strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]


def _diff(a, b):
    return list((b - a).elements()), list((a - b).elements())


def audit_report(rev, orig=None, lang="auto"):
    """Returns the text nsfc-humanizer's academic_audit.py prints, plus a count of flagged items."""
    out, flagged = [], 0
    if orig is not None:
        out.append("=== 1. Factual Integrity Diff (Numbers & Citations) ===")
        added, removed = _diff(Counter(NUM_RE.findall(orig)), Counter(NUM_RE.findall(rev)))
        out.append(f"Added numbers in revision   : {added if added else 'None (OK)'}")
        out.append(f"Removed numbers from orig   : {removed if removed else 'None (OK)'}")
        added_c, removed_c = _diff(Counter(CITE_RE.findall(orig)), Counter(CITE_RE.findall(rev)))
        out.append(f"Added citations in revision : {added_c if added_c else 'None (OK)'}")
        out.append(f"Removed citations from orig : {removed_c if removed_c else 'None (OK)'}")
        out.append("")
        flagged += len(added) + len(removed) + len(added_c) + len(removed_c)

    lang = detect_lang(rev) if lang == "auto" else lang
    if lang in ("zh", "both"):
        out.append("=== 2. Chinese Academic / NSFC Audit ===")
        paras = split_paragraphs(rev)
        bold = len(re.findall(r"\*\*[^*]+\*\*", rev))
        out.append(f"Paragraphs: {len(paras)} | Total chars: {len(rev)} | Markdown bold spans: {bold} (guardrail <= 5/page)")
        total_closers = 0
        for idx, p in enumerate(paras, 1):
            hits = [w for w in ZH_AI_WORDS if w in p]
            closers = [c for c in ZH_CLOSER_CLICHES if c in p]
            total_closers += len(closers)
            triads = ZH_TRIAD_RE.findall(p)
            vagues = [v for rx in ZH_VAGUE_ATTR for v in rx.findall(p)]
            flags = []
            if hits:
                flags.append(f"AI-words[{'EXCEEDS (>2)' if len(hits) > 2 else 'check'}]: {hits}")
            if closers:
                flags.append(f"Cliché-closer: {closers}")
            if triads:
                flags.append(f"Triad-structure: {len(triads)}")
            if vagues:
                flags.append(f"Vague-attribution(uncited?): {vagues}")
            if flags:
                out.append(f"  P{idx}: " + " | ".join(flags))
            flagged += len(hits) + len(closers) + len(triads) + len(vagues)
        if total_closers > 1:
            out.append(f"  [WARN] Total cliché closers = {total_closers} (guardrail <= 1)")
        out.append("")
    if lang in ("en", "both"):
        out.append("=== 3. English Biomedical / Academic Audit ===")
        em = rev.count("—") + rev.count("--")
        out.append(f"Em-dashes: {em} (prefer 0 in biomedical prose)")
        for idx, p in enumerate(split_paragraphs(rev), 1):
            if len(re.findall(r"[A-Za-z]", p)) < 40:
                continue  # mostly Chinese paragraph
            sents = split_en_sentences(p)
            lens = [len(WORD_RE.findall(s)) for s in sents]
            sd = __import__("statistics").stdev(lens) if len(lens) >= 3 else 0.0  # lazy: saves ~60 ms start-up
            note = " [LOW RHYTHM VARIATION]" if (len(lens) >= 4 and sd < 4.0) else ""
            out.append(f"  P{idx}: {len(sents)} sents, word counts={lens}, sd={sd:.1f}{note}")
            openers = [m.group(0).lower() for m in (OPENER_RE.match(s) for s in sents) if m]
            rep = [k for k, v in Counter(openers).items() if v >= 3]
            if rep:
                out.append(f"    Repeated openers (>=3): {rep}")
            cand = [f'"{m.group(0)}" ({c})' for rx, c in EN_CANDIDATES for m in rx.finditer(p)]
            if cand:
                out.append(f"    Candidate tells ({len(cand)}): " + ", ".join(cand))
            flagged += len(cand)
        out.append("")
    return "".join(line + "\n" for line in out), flagged

# ------------------------------------------------------------------ CLI


def _read(path, label):
    if path == "-":
        return sys.stdin.read()
    p = Path(path)
    if not p.is_file():
        raise SystemExit(_bad(f"{label} not found: {path}"))
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise SystemExit(_bad(f"{label} is not UTF-8 text: {path}"))


def _bad(msg):
    print(f"Error: {msg}", file=sys.stderr)
    return 2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["scan"]:  # bu-dai-biao CLI: scan.py FILE|- [--summary]
        if len(argv) < 2:
            sys.stdout.write(SCAN_DOC + "\n")
            return 1
        sys.stdout.write(scan_report(_read(argv[1], "file"), "--summary" in argv)[0])
        return 0
    if argv[:1] == ["audit"]:  # nsfc-humanizer CLI
        ap = argparse.ArgumentParser(prog="deslop_zh.py audit")
        ap.add_argument("--revised")
        ap.add_argument("--original")
        ap.add_argument("--lang", choices=["auto", "zh", "en", "both"], default="auto")
        a = ap.parse_args(argv[1:])
        rev = _read(a.revised, "--revised") if a.revised else sys.stdin.read()
        orig = _read(a.original, "--original") if a.original else None
        sys.stdout.write(audit_report(rev, orig, a.lang)[0])
        return 0

    ap = argparse.ArgumentParser(description="Find AI tone in Chinese and English drafts, per model.")
    ap.add_argument("file", nargs="?", help="draft to check, or - for stdin")
    ap.add_argument("--original", help="earlier version: report numbers and citations that changed")
    ap.add_argument("--lang", choices=["auto", "zh", "en", "both"], default="auto")
    ap.add_argument("--summary", action="store_true", help="only the per-model table and the audit")
    ap.add_argument("--fail-over", type=float, metavar="D",
                    help="exit 1 if any model's weighted density per 1,000 chars exceeds D, or a number/citation changed")
    ap.add_argument("--demo", action="store_true", help="check examples/gpt-report.md against examples/original.md")
    a = ap.parse_args(argv)
    if a.demo:
        a.file, a.original = str(HERE / "examples" / "gpt-report.md"), str(HERE / "examples" / "original.md")
    if not a.file:
        ap.print_usage(sys.stderr)
        return _bad("give a file, - for stdin, or --demo")
    text = _read(a.file, "file")
    orig = _read(a.original, "--original") if a.original else None

    scan, dens = scan_report(text, a.summary)
    audit, _ = audit_report(text, orig, a.lang)
    sys.stdout.write("##### Model tics (bu-dai-biao)\n" + scan + "\n##### Academic audit (nsfc-humanizer)\n" + audit)
    worst = max(dens.items(), key=lambda kv: kv[1])
    changed = orig is not None and any(any(_diff(Counter(rx.findall(orig)), Counter(rx.findall(text))))
                                       for rx in (NUM_RE, CITE_RE))
    head = (f"most likely tics = {worst[0]} ({worst[1]:.1f} per 1,000 chars)" if worst[1] > 0
            else "no model tics found")
    print(f"deslop-zh: {head}" + ("; numbers or citations changed" if changed else ""))
    if a.fail_over is not None and (worst[1] > a.fail_over or changed):
        return 1
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    # Universal newlines on stdin everywhere, as Windows Python does (upstream cases were recorded there).
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(newline=None)
    raise SystemExit(main())
