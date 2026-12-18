# roleclass

Classify every Python function by the **role** it plays, then point at the files
that mix too many roles and should probably be split.

No third-party dependencies. Python 3.8+ (uses `ast` + `fnmatch` only).

## Roles

| role | meaning |
|---|---|
| `io` | reads/writes files, network, database, sockets, subprocesses |
| `logic` | computation, transformation, data-structure work |
| `validate` | input/state validation, guards, assertions, type checks |
| `errors` | exception handling, retries, fallbacks, failure cleanup |
| `cli_output` | user-facing output: print/log/CLI wiring/progress/prompts |
| `setup` | configuration, environment, registration, defaults, wiring |
| `unclassified` | no rule fired — reported, never guessed |

## Usage

```bash
python roleclass.py PATH [PATH ...] [options]

  --min-share 0.20      share of a file's functions a role needs to count toward mixing
  --min-functions 8     a file needs this many functions to be a split candidate
  --top 10              how many candidates to print per project
  --json OUT.json       machine-readable dump (functions + files + the rule table)
  --md OUT.md           markdown report
  --include-tests       keep tests/ and test_*.py in the ranking
  --exclude DIR         extra directory to skip (repeatable)
  --max-file-bytes N    skip larger files (default 400000)
  --explain-rules       print the rule table and exit
  --selftest            run the built-in rule self-test and exit
  --quiet               no console tables
```

Example:

```bash
python roleclass.py ~/src/mypkg --md report.md --json out.json --top 10
```

## How a function is classified

Three independent evidence sources, summed per role:

1. **name rules** — regexes on snake_case tokens (`read_*`, `*_config`, `validate_*`),
   weight 1-2, capped at 4 per role so a long name cannot dominate.
2. **call rules** — the dotted name of every call in the body matched against a
   pattern table (`open`, `json.load`, `*.execute`, `requests.*`, `click.echo`, …),
   weight 1-3.
3. **structural rules** — attribute accesses (`.read`, `.fetchall`, `.stdout`),
   decorators (`@click.command`, `@pytest.fixture`, `@property`) and node kinds
   (`try`/`except`/`raise`/`assert`/`global`/loops/arithmetic-only bodies).
4. **substring rules** on the last segment of a call/attribute name, for library-specific
   wrappers no dotted pattern can enumerate: `_download_webpage`, `_download_json`,
   `compat_urllib_request.urlopen`, `sanitized_request` all count as `io`.

**Decision rule:** the body wins whenever it carries any signal; the function name
decides only when the body is silent (a thin wrapper that forwards a call). A
function whose name role and body role disagree is flagged as a *name/ast conflict*.
A function with no signal at all is `unclassified`.

`--explain-rules` prints the complete table with weights; `--json` embeds it, so a
report always says which rules produced it.

## Per-file output

* `shares` — role shares by function count (over the file's classified functions)
* `mixing` — how many roles hold at least `--min-share` of the file
* `entropy` — normalised entropy of the role distribution (0 = one job, 1 = even spread)
* `split score` — `mixing * (1 + entropy) * log2(1 + n_functions) + log2(1 + longest_lines)`,
  used for ranking
* `longest_function` / `longest_lines` — the biggest function in the file

The console and markdown output also print **biggest single functions**, because a file
that is one 900-line function never mixes roles and would otherwise be invisible to the
mixing metric.

## Known limits

* Thin delegators (`def get(...): return self._cache.get(...)`) have no recognisable
  signal and end up `unclassified`; that is intentional.
* Methods on unknown receivers (`self._disk.put(...)`) cannot be resolved without
  type inference, so their calls are invisible.
* Raising `KeyError`/`ValueError` for contract reasons is scored as `validate`, which
  over-labels dict-like accessors.
* `@property` accessors get a small `logic` weight and therefore read as `logic`.
* Test bodies are full of `assert`; tests are reported separately and excluded from
  the split ranking unless `--include-tests` is passed.
* Nested functions are counted as part of their parent (they are not separate units).
* Name heuristics are English-centric; non-English identifiers fall back to AST only.
* A giant data literal (a 1,500-line user-agent list) reads as a `logic` function.
* Files with fewer than `--min-functions` functions are not split candidates; use the
  "biggest single functions" list for those.
* Raising for contract reasons (`raise KeyError`) scores as `validate`, which over-labels
  parsers and dict-like accessors.

## Self-test

```bash
python roleclass.py --selftest      # 14 synthetic functions, all must pass
python -m pytest test_roleclass.py -q
```
