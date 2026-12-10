<div align="center">

# deslop-zh

**Find the AI tone in Chinese drafts, per model (GPT, DeepSeek, Claude): 75 tic patterns plus an academic audit, one Python file.**

Most humanizers fight 2023 English tells like "delve". Chinese output from GPT-6.x, DeepSeek V4 and Claude 5.x has its own tics. deslop-zh joins two small, evidence-based checkers into one command that also proves a rewrite kept every number.

Works with **Claude Code** and **Codex**.

[![CI](https://github.com/Dodai0419/deslop-zh/actions/workflows/ci.yml/badge.svg)](https://github.com/Dodai0419/deslop-zh/actions/workflows/ci.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg) ![Status: prototype](https://img.shields.io/badge/status-prototype-orange.svg) ![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg) ![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)

![deslop-zh --demo output](docs/demo.svg)

</div>

## Quick start

```bash
git clone https://github.com/Dodai0419/deslop-zh && cd deslop-zh
python deslop_zh.py --demo
```

The demo checks `examples/gpt-report.md` (a quarterly report rewritten by a model) against `examples/original.md`. The last lines of its output:

```text
=== 1. Factual Integrity Diff (Numbers & Citations) ===
Added numbers in revision   : ['35']
Removed numbers from orig   : ['310', '40', '40', '12', '2024']
Removed citations from orig : ['(Smith, 2024)']
...
deslop-zh: most likely tics = gpt-codex (114.9 per 1,000 chars); numbers or citations changed
```

So the rewrite reads like GPT (engineering slang, "not proven" hedges, "if you want, I can..."), and it quietly changed a latency from 40 ms to 35 ms and dropped a citation.

## Before and after

Per-model table for the model's draft and for a human rewrite with the same facts:

![per-model table before and after](docs/before-after.svg)

```bash
python deslop_zh.py scan examples/gpt-report.md --summary
python deslop_zh.py scan examples/clean-zh.md --summary
```

GPT density drops from 114.9 to 0.0 per 1,000 characters; every model is at 0.0 after the rewrite.

## The problem

- **Generic lists miss Chinese model tics.** Deleting "delve" does nothing for "补齐了验收口径，链路已闭环" (GPT-6.x engineering slang) or "不是……而是……" (a DeepSeek habit).
- **Two good checkers, two commands.** bu-dai-biao scores tics per model; nsfc-humanizer audits academic clichés and diffs numbers and citations between versions. Running both means two tools and two reads of the text.
- **Rewrites break facts.** An agent asked to "remove the AI tone" can change a number or drop a citation, and nobody notices.

## The solution

| Idea | Fixes |
|------|-------|
| **Per-model tic scan** | 75 weighted patterns in 5 groups (gpt-codex, deepseek, claude, shared, claude-en), each with a hint. Prints a density per 1,000 characters for every model, then every hit with line and context. |
| **Academic audit in the same run** | Empty Chinese academic words (赋能, 至关重要), cliché closers (综上所述), 首先/其次/最后 triads, uncited "研究表明", plus English filler, rhythm and openers. |
| **Number and citation diff** | `--original before.md` lists every number and citation the rewrite added or removed. |
| **One command, a CI gate** | `--fail-over 50` exits 1 when any model's density is above 50, or when a number or citation changed. |
| **Same output, proven** | `scan` and `audit` print byte for byte what the two original scripts print (44/44 recorded cases; 2 documented differences for missing files). |

## What each group looks for

The pattern bank is bu-dai-biao's `patterns.json`, unchanged. Each pattern has an id, a weight and a hint; the hints are printed in Chinese, as upstream writes them.

| Group | Patterns | Typical tics (English gloss) |
|---|---|---|
| gpt-codex | 22 | stacked negations ("not necessarily", "doesn't mean"); pre-emptive limits ("based on this alone we cannot..."); "still to be verified" tails; invented engineering slang ("receipt", "acceptance criteria", "pipeline closed loop"); violent or medical metaphors ("cut one more knife", "root cause"); progress narration ("I will first..."); pushing the user to confirm ("if you agree, reply and I start"); semicolon chains |
| deepseek | 22 | "not A, but B"; "that's enough"; paired dashes for asides; stock gestures (blinking, a moving Adam's apple); forced uplift at the end ("perhaps this is the meaning of..."); sci-fi imagery (quantum, entropy, topology); over-precise numbers ("3.7 cm") |
| claude | 11 | agreeing openers ("you're right"); praising the question; "actually", "honestly"; bold colon mini-headings; "one more thing,"; closing offers ("want me to...?") |
| shared | 11 | "not only... but also"; empty uplift ("marks a new chapter", "milestone"); vague attribution ("studies show", "experts believe"); grand openers ("with the rapid development of..."); filler transitions ("it should be noted", "in summary"); marketing words ("empower", "seamless"); chat leftovers ("hope this helps"); academic boilerplate |
| claude-en | 9 | English Claude tics: "this matters", "It is not X. It is Y.", "honestly", "here's the thing", stock metaphors ("load-bearing"), report vocabulary ("verdict", "gating"), "serves as", em dashes |

The academic audit adds 17 Chinese AI words, 9 cliché closers, 3 vague-attribution patterns, the 首先/其次/最后 triad, and 24 English candidate patterns, all from nsfc-humanizer.

## Usage

```bash
python deslop_zh.py examples/gpt-report.md
python deslop_zh.py examples/gpt-report.md --original examples/original.md
python deslop_zh.py examples/gpt-report.md --fail-over 50
python deslop_zh.py examples/clean-zh.md --fail-over 50
python deslop_zh.py audit --revised examples/gpt-report.md --lang zh
python deslop_zh.py - < examples/gpt-report.md
```

| Command | What it does | Exit |
|---|---|---|
| `python deslop_zh.py FILE` | per-model tic scan, then the academic audit | 0 |
| `... --original OLD` | adds the number and citation diff | 0 |
| `... --summary` | per-model table only (no per-hit lines) | 0 |
| `... --fail-over D` | gate: exit 1 if a model density > D, or a number/citation changed | 0 / 1 |
| `... --lang zh|en|both` | force the audit language (default: auto) | 0 |
| `python deslop_zh.py scan FILE [--summary]` | bu-dai-biao's `scan.py` output, unchanged | 0 |
| `python deslop_zh.py audit --revised FILE [--original OLD]` | nsfc-humanizer's `academic_audit.py` output, unchanged | 0 |
| `python deslop_zh.py -` | read the draft from stdin | 0 |
| missing file, non-UTF-8 file, no file | one-line error on stderr | 2 |

### Reading the scan

- The table is sorted by density. The top model is the one whose tics the text has most of; it is not proof of authorship.
- English words count as 1.5 Chinese characters when computing density (upstream's rule).
- Code in backticks and fenced blocks is ignored.

### Reading the audit

- Section 1 (only with `--original`): every number and citation that changed. Anything here after a style-only rewrite is a bug.
- Section 2: Chinese paragraphs with AI words (`EXCEEDS (>2)` when more than two), closers, triads and uncited attributions.
- Section 3: English paragraphs with sentence lengths, low rhythm variation, repeated openers and candidate tells.

## Use with Claude Code

```bash
/plugin marketplace add Dodai0419/deslop-zh
/plugin install deslop-zh@deslop-zh
```

Then ask: "Check report.md for AI tone, tell me which model it sounds like, and rewrite the hits without changing any number." The skill makes the agent re-run with `--original` so a changed number is caught.

## Use with Codex (ChatGPT)

Plugin route (the repo ships `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`): add this repo as a local plugin source in Codex.

Skill route:

```bash
git clone https://github.com/Dodai0419/deslop-zh && cp -r deslop-zh/skills/* ~/.codex/skills/
```

Or copy `AGENTS.md` into your project root.

## Benchmarks

Measured with `python bench/bench.py` (standard library only, about 10 s). Windows 11, Python 3.11.1, min-median of 5 runs, A/A spread of the original scan against itself 6.8% in that run. The "original" columns run verbatim copies of both upstream scripts (`bench/reference_scan.py`, `bench/reference_academic_audit.py`).

| | originals (bu-dai-biao + nsfc-humanizer) | deslop-zh | |
|-|-|-|-|
| demo report from the CLI, cold (originals: 2 processes) | 874–959 ms | 494–513 ms | 1.8x faster |
| tic scan, warm in-process call | same as upstream (no measurable difference) | | |
| same output as upstream | | 44/44 recorded cases (2 known diffs, see KNOWN-DIFFS.md) | |
| lines of code | 91 + 191 = 282 (two scripts) | 285 (both, plus the combined CLI, gate and input checks) | |
| dependencies | Python stdlib | Python stdlib | |

Where the time goes: most of a cold run is Python start-up, so running one process instead of two is the whole win (plus importing `statistics` only when an English paragraph needs it). The scan itself is not faster: Python's regex cache already makes upstream's per-call compile cheap, so we do not claim a warm speed-up. The bench asserts both scans print the same text before timing anything, and stops with `NOISY MACHINE` (exit 3) if the A/A spread is above 15% three times. Your numbers will differ by machine.

## How the parity is checked

- `tests/upstream_cases.jsonl`: 24 scan cases and 22 audit cases run through the original scripts: the demo files, empty text, one character, CRLF text, code spans, emoji and accented text, English-only text, mixed text, forced `--lang`, a 25x report, a missing file, and no arguments.
- The test replays each case through `deslop_zh.py scan ...` / `deslop_zh.py audit ...` and compares stdout and exit code. Only line endings are normalized (recorded on Windows, checked on Linux CI).
- Re-record with `python tests/record_upstream.py <bu-dai-biao clone> <nsfc-humanizer clone>`. The recordings are never edited by hand.
- Missing input files exit 2 with one line instead of a traceback; both cases are listed in [KNOWN-DIFFS.md](KNOWN-DIFFS.md).

## FAQ

**Is this an AI detector?** No. A high density means the text has many tics of that model. Human writers who read a lot of model output pick them up too.

**Why per model?** The tics differ. GPT-6.x rarely uses dashes; DeepSeek uses paired dashes for asides; Claude opens with agreement. One list for all models over-fixes some texts and misses others.

**Will fixing every hit make text "human"?** It removes known tics. It does not add facts, a voice or a point. Keep the numbers, names and citations, and check them with `--original`.

## Inspired by

- [skitse/bu-dai-biao](https://github.com/skitse/bu-dai-biao): per-model Chinese tic lists with evidence, and the scan script (MIT, copied with notice).
- [Dr-Lay/nsfc-humanizer](https://github.com/Dr-Lay/nsfc-humanizer): the bilingual academic audit and the number/citation diff (MIT, ported with notice).

## Roadmap

- [ ] `--json` output for both sections.
- [ ] Folder mode: one table per file and a total.
- [ ] Track upstream pattern updates with a re-record job.

## License

MIT. Portions copyright (c) 2026 bu-dai-biao contributors and Dr-Lay; see [NOTICE](NOTICE).


## Part of the deslop series

Five small tools that catch what AI-made work looks like, each at a different stage:

| Repo | Stage | What it checks |
|---|---|---|
| [deslop-ui](https://github.com/Dodai0419/deslop-ui) | Built site on disk | AI-look signs and launch blockers in your `dist/` folder, line by line |
| [deslop-lint](https://github.com/Dodai0419/deslop-lint) | Docs and site copy in CI | 117 AI-writing checks that fail the build |
| **deslop-zh** (this repo) | Chinese drafts | AI tics per model (GPT, DeepSeek, Claude), plus proof the rewrite kept every number |
| [slop-scan](https://github.com/Dodai0419/slop-scan) | Live page in a browser | Every slop tell circled in red pen on a screenshot, with the fix |
| [slop-lock](https://github.com/Dodai0419/slop-lock) | English drafts | AI tells in a draft, then proof the rewrite kept every number, citation and link |

All tools, one install pattern: [github.com/Dodai0419](https://github.com/Dodai0419)
