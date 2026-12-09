# Verbatim copy of Dr-Lay/nsfc-humanizer scripts/academic_audit.py at c083f30 (MIT, see NOTICE).
# Used only by bench/bench.py as the "original" column. Do not edit.
#!/usr/bin/env python3
"""
academic_audit.py - Zero-dependency bilingual (ZH / EN) mechanical auditor for
the nsfc-humanizer skill.

Checks what LLMs often miscount during academic and grant editing:
1. Numeric & citation integrity diff between original and revised text
   (catches hallucinated/altered numbers, p-values, or citation indices).
2. English AI-tell candidates, over-claiming verbs, em-dashes, sentence length
   uniformity (rhythm/burstiness), and repeated sentence openers.
3. Chinese academic/NSFC AI-tell candidates, hollow macro-closers, vague
   attributions, paragraph-ending summary clichés, triad overuse, and bolding count.

Standard library only. Always exits 0 so it can safely run inside agent loops.
"""

import argparse
import re
import statistics
import sys
from collections import Counter

EN_CANDIDATES = [
    (r"\bdelv(?:e|es|ed|ing)\b", "AI vocabulary"),
    (r"\btapestry\b", "AI vocabulary"),
    (r"\btestament\b", "AI vocabulary"),
    (r"\bpivotal\b", "AI vocabulary / hype"),
    (r"\bmultifaceted\b", "AI vocabulary"),
    (r"\bintrica(?:te|cies|cy)\b", "AI vocabulary"),
    (r"\bunderscor(?:e|es|ed|ing)\b", "AI vocabulary"),
    (r"\bshowcas(?:e|es|ed|ing)\b", "AI vocabulary"),
    (r"\bfoster(?:s|ed|ing)?\b", "AI vocabulary"),
    (r"\bgroundbreaking\b", "Significance hype"),
    (r"\bparadigm shift\b", "Significance hype"),
    (r"\bpaves? the way\b", "Significance hype"),
    (r"\bsheds? (?:new )?light on\b", "Significance hype"),
    (r"\bof paramount importance\b", "Significance hype"),
    (r"\bbridges? the gap\b", "Significance hype"),
    (r"\b(?:serves?|served|serving) as\b", "Copula avoidance"),
    (r",\s+(?:highlighting|underscoring|emphasizing|reflecting)\b", "Superficial -ing tail"),
    (r"\bIn recent years\b", "Formulaic opener"),
    (r"\bWith the rapid development of\b", "Formulaic opener"),
    (r"\bIt is worth noting that\b", "Filler"),
    (r"\bIn order to\b", "Wordy filler"),
    (r"\bDue to the fact that\b", "Wordy filler"),
    (r"\b(?:prove|proves|proved|guarantee|guarantees)\b", "Potential over-claiming verb"),
    (r"\b(?:markedly|remarkably|strikingly|dramatically|profoundly)\b", "Intensifier cluster check"),
]

ZH_AI_WORDS = [
    "赋能", "抓手", "新范式", "至关重要", "尤为值得关注", "深刻剖析",
    "夯实基础", "奠定坚实基础", "开辟新道路", "开辟了新视野", "提供了全新思路",
    "凸显了", "彰显了", "不容忽视", "不言而喻", "毫无疑问", "填补了空白",
]

ZH_CLOSER_CLICHES = [
    "综上所述", "由此可见", "此案例印证了", "此案例揭示了", "总而言之",
    "这充分说明", "这提示我们", "具有广阔的应用前景", "具有重要的理论意义和临床应用价值",
]

ZH_VAGUE_ATTR = [
    r"(?:大量|众多|许多|多项)?研究表明(?!\s*[\[\(（\d])",
    r"(?:业内|领域内)?专家(?:普遍)?认为",
    r"学术界(?:普遍)?公认",
]

ZH_TRIAD_RE = re.compile(r"首先[^。！？\n]{2,80}其次[^。！？\n]{2,80}(?:再次|最后|此外)")
NUM_RE = re.compile(r"(?<![A-Za-z_])\d+(?:[.,]\d+)?%?")
CITE_RE = re.compile(r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]|\([A-Z][A-Za-z-]+(?:\s+et\s+al\.)?,?\s*\d{4}[a-z]?\)")


def detect_lang(text: str) -> str:
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_chars = len(re.findall(r"[A-Za-z]", text))
    if zh_chars > 20 and en_chars > 60:
        return "both"
    return "zh" if zh_chars >= max(10, en_chars // 3) else "en"


def split_paragraphs(text: str):
    return [p.strip() for p in re.split(r"\n\s*\n+", text.strip()) if p.strip()]


def split_en_sentences(para: str):
    cleaned = re.sub(r"\b(?:e\.g|i\.e|et al|vs|Fig|Figs|Ref|No|Dr|Prof)\.", lambda m: m.group(0).replace(".", "§"), para)
    sents = [s.replace("§", ".").strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
    return sents


def audit_integrity(orig: str, rev: str):
    print("=== 1. Factual Integrity Diff (Numbers & Citations) ===")
    orig_nums = Counter(NUM_RE.findall(orig))
    rev_nums = Counter(NUM_RE.findall(rev))
    added_nums = list((rev_nums - orig_nums).elements())
    removed_nums = list((orig_nums - rev_nums).elements())
    print(f"Added numbers in revision   : {added_nums if added_nums else 'None (OK)'}")
    print(f"Removed numbers from orig   : {removed_nums if removed_nums else 'None (OK)'}")

    orig_cites = Counter(CITE_RE.findall(orig))
    rev_cites = Counter(CITE_RE.findall(rev))
    added_c = list((rev_cites - orig_cites).elements())
    removed_c = list((orig_cites - rev_cites).elements())
    print(f"Added citations in revision : {added_c if added_c else 'None (OK)'}")
    print(f"Removed citations from orig : {removed_c if removed_c else 'None (OK)'}")
    print()


def audit_zh(text: str):
    print("=== 2. Chinese Academic / NSFC Audit ===")
    paras = split_paragraphs(text)
    bold_cnt = len(re.findall(r"\*\*[^*]+\*\*", text))
    print(f"Paragraphs: {len(paras)} | Total chars: {len(text)} | Markdown bold spans: {bold_cnt} (guardrail <= 5/page)")

    total_closers = 0
    for idx, p in enumerate(paras, 1):
        hits = [w for w in ZH_AI_WORDS if w in p]
        closers = [c for c in ZH_CLOSER_CLICHES if c in p]
        total_closers += len(closers)
        triads = ZH_TRIAD_RE.findall(p)
        vagues = []
        for pat in ZH_VAGUE_ATTR:
            vagues.extend(re.findall(pat, p))
        flags = []
        if hits:
            status = "EXCEEDS (>2)" if len(hits) > 2 else "check"
            flags.append(f"AI-words[{status}]: {hits}")
        if closers:
            flags.append(f"Cliché-closer: {closers}")
        if triads:
            flags.append(f"Triad-structure: {len(triads)}")
        if vagues:
            flags.append(f"Vague-attribution(uncited?): {vagues}")
        if flags:
            print(f"  P{idx}: " + " | ".join(flags))

    if total_closers > 1:
        print(f"  [WARN] Total cliché closers = {total_closers} (guardrail <= 1)")
    print()


def audit_en(text: str):
    print("=== 3. English Biomedical / Academic Audit ===")
    em_dashes = text.count("—") + text.count("--")
    print(f"Em-dashes: {em_dashes} (prefer 0 in biomedical prose)")

    paras = split_paragraphs(text)
    for idx, p in enumerate(paras, 1):
        # Skip mostly Chinese paragraphs in bilingual texts
        if len(re.findall(r"[A-Za-z]", p)) < 40:
            continue
        sents = split_en_sentences(p)
        lens = [len(re.findall(r"\b[\w'-]+\b", s)) for s in sents]
        sd = statistics.stdev(lens) if len(lens) >= 3 else 0.0
        rhythm_note = " [LOW RHYTHM VARIATION]" if (len(lens) >= 4 and sd < 4.0) else ""
        print(f"  P{idx}: {len(sents)} sents, word counts={lens}, sd={sd:.1f}{rhythm_note}")

        openers = [re.findall(r"^[A-Za-z]+", s)[0].lower() for s in sents if re.findall(r"^[A-Za-z]+", s)]
        rep_openers = [k for k, v in Counter(openers).items() if v >= 3]
        if rep_openers:
            print(f"    Repeated openers (>=3): {rep_openers}")

        cand_hits = []
        for pat, cat in EN_CANDIDATES:
            for m in re.finditer(pat, p, flags=re.IGNORECASE):
                cand_hits.append(f'"{m.group(0)}" ({cat})')
        if cand_hits:
            print(f"    Candidate tells ({len(cand_hits)}): " + ", ".join(cand_hits))
    print()


def main():
    parser = argparse.ArgumentParser(description="Bilingual academic/NSFC mechanical auditor.")
    parser.add_argument("--revised", help="Path to revised text file (reads stdin if omitted)")
    parser.add_argument("--original", help="Optional path to original text file for number/citation diff")
    parser.add_argument("--lang", choices=["auto", "zh", "en", "both"], default="auto")
    args = parser.parse_args()

    rev = open(args.revised, encoding="utf-8").read() if args.revised else sys.stdin.read()
    if args.original:
        orig = open(args.original, encoding="utf-8").read()
        audit_integrity(orig, rev)

    lang = detect_lang(rev) if args.lang == "auto" else args.lang
    if lang in ("zh", "both"):
        audit_zh(rev)
    if lang in ("en", "both"):
        audit_en(rev)


if __name__ == "__main__":
    main()
