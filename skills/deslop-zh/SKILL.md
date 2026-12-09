---
name: deslop-zh
description: Use when writing, editing or reviewing Chinese (or mixed Chinese/English) text such as reports, grant proposals, papers, posts or UI copy, to find model-specific AI tone (GPT, DeepSeek, Claude tics), empty academic phrases, vague attributions, and numbers or citations that changed during a rewrite.
---

# deslop-zh

One Python file, no dependencies. Per-model tic lists come from skitse/bu-dai-biao, the academic audit from Dr-Lay/nsfc-humanizer.

## Run

```bash
python deslop_zh.py draft.md                          # tic table per model + academic audit
python deslop_zh.py draft.md --original before.md     # also list numbers/citations added or removed
python deslop_zh.py draft.md --fail-over 50           # exit 1 if any model scores > 50 per 1,000 chars
python deslop_zh.py scan draft.md --summary           # only the per-model table
python deslop_zh.py audit --revised draft.md          # only the academic audit
```

Run commands from the repository root (paths are relative to it). Exit codes: 0 done, 1 over the `--fail-over` limit (or a number/citation changed while `--fail-over` is set), 2 bad input.

## Workflow for the agent

1. Run `python deslop_zh.py draft.md --original before.md` when you rewrote someone's text; otherwise without `--original`.
2. Read the model with the highest density. Fix the hits in its section first; each hit shows the line, the matched words, a hint and context.
3. Never change numbers or citations while rewriting. If section 1 of the audit lists an added or removed number, put the original back.
4. Rewrite the hits in plain words for the reader's register (chat, report, document, paper). Do not add invented first-person feelings.
5. Re-run. A lower density is the goal; zero is not required. This is a rewrite aid, not an AI detector.

## Limits

- Densities show how many tics of a model the text has, not who wrote it.
- Word lists target Chinese output of GPT-6.x, DeepSeek V4 and Claude 5.x (as collected upstream), plus a short English list.
