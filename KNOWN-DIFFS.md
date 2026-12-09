# Known differences from upstream

deslop-zh keeps the output of both original tools byte for byte, except for these cases (the replay test accepts exactly our output for them):

| Input | Upstream output | deslop-zh output | Why |
|---|---|---|---|
| `scan.py no-such-file.md` (bu-dai-biao) | Python traceback (`FileNotFoundError`), exit 1, empty stdout | `Error: file not found: no-such-file.md` on stderr, exit 2, empty stdout | Bad input exits 2 with one line, never a traceback |
| `academic_audit.py --revised no-such-file.md` (nsfc-humanizer) | Python traceback (`FileNotFoundError`), exit 1, empty stdout | `Error: --revised not found: no-such-file.md` on stderr, exit 2, empty stdout | Same |

A file that is not UTF-8 also exits 2 with one line (upstream: `UnicodeDecodeError` traceback). That case is not in the recordings.
