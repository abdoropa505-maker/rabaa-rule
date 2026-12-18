# Evidence

Three experiments on open-source projects, December 2026. All work was done on local clones. No pull request was sent to any upstream repository, and no project of the author's was touched.

English | [العربية](EVIDENCE.ar.md)

## Method

The same measurement script ran before and after each change, on the same clone:

- lines in the largest file, lines in the longest function
- cyclomatic complexity per function: maximum, mean, total; and decision points
- number of functions and files, lines in the project
- dependency edges between modules, and how many modules import one file
- the share of a unit's vocabulary that does not appear outside the unit
- test results, and a byte comparison of program output before and after

Cyclomatic complexity is counted as decision points + 1 per function, so a new function adds 1 by itself.

---

## 1. sqlmap

The target was `cmdLineParser` in `lib/parse/cmdline.py`: 1160 lines, and the 16 option groups in the tool's own `--help` gave the list of responsibilities.

| metric | before | after |
|---|---|---|
| lines in the function | 1160 | 32 |
| longest function in the file | 1160 | 214 |
| functions in the file | 8 | 29 |
| total complexity | 118 | 139 |
| mean complexity per function | 14.75 | 4.79 |
| max complexity | 101 | 86 |
| functions over 100 lines | 1 | 4 |
| lines in the file | 1257 | 1308 |
| modules importing `lib/core/common.py` | 85 | 15 |
| lines in `lib/core/common.py` | 6111 | 4822 |
| dependency edges in the project | 804 | 881 |
| decision points in the project | 110 | 102 |

After the split, the argv processing was simplified separately: 8 of its 46 conditions became rules, and max complexity in that part went from 86 to 26.

**Verification**

- `--help` byte-identical before and after, apart from the ASCII banner that changes on every run (checked with two consecutive runs).
- Seven different argv cases produced the same arguments: the two output files, 46 KB each, were identical.
- `--smoke-test` passed before and after.
- `add_argument` calls: 275 before, 275 after.
- 123 test cases across three versions: no difference in stdout, exit code or argument values.

**Numbers that got worse**

- lines in the file: 1257 → 1308 (+4.1%)
- total complexity: 118 → 139 (+17.8%); the rise is 21, the number of new functions
- functions over 100 lines: 1 → 4
- dependency edges: 804 → 881 (+9.6%)

---

## 2. tqdm

`tqdm/std.py` held three parts: exceptions, formatting, and the progress bar.

| metric | before | after |
|---|---|---|
| largest file | 1534 | 1107 |
| longest function | 200 | 181 |
| max complexity | 52 | 40 |
| functions over 100 lines | 4 | 3 |
| functions over 50 lines | 14 | 16 |
| internal dependency ratio | 1.35 | 1.39 |
| modularity (Q) | 0.294 | 0.311 |
| tests | 201 passed | 201 passed |

**Verification.** 201 tests passed before and after. `format_meter` output was identical character for character in six cases.

**Numbers that got worse**

- functions over 50 lines: 14 → 16
- internal dependency ratio: 1.35 → 1.39

---

## 3. python-diskcache

5407 lines, 7 modules, 249 tests. `core.py` was 2456 lines, 45% of the project; the longest function was `__init__` at 172 lines; the most complex function was `check` at 25; and five of the seven modules imported `core.py`.

| metric | before | after |
|---|---|---|
| largest file | 2456 | 2151 |
| longest function | 172 | 131 |
| max complexity | 25 | 20 |
| functions over 100 lines | 5 | 3 |
| modules | 7 | 9 |
| lines in the project | 5407 | 5470 |
| total complexity | 688 | 694 |
| decision points | 454 | 454 |
| mean complexity per function | 2.94 | 2.89 |
| modules importing `core.py` | 5 | 3 |
| tests | 249 passed | 249 passed |

**Verification.** 249 tests passed before and after. Two lines in the tests changed: `mock.patch("diskcache.core.open")` became `mock.patch("diskcache.disk.open")` because `open` moved with the code. Every old name stayed importable from `diskcache.core`.

**Numbers that got worse**

- lines in the project: 5407 → 5470 (+1.2%)
- total complexity: 688 → 694 (+0.9%)
- decision points: 454 → 454
- modules: 7 → 9

---

## Measurements across projects

**Independence.** The share of a unit's vocabulary that does not appear outside the unit, on five projects and, for comparison, on a text divided into 114 units:

| corpus | share |
|---|---|
| django | 58.1% |
| sqlmap | 61.4% |
| a text of 114 units | 62.2% |
| requests | 66.2% |
| tqdm | 70.6% |
| redis | 71.9% |

**Direction of dependencies.** The share of dependencies that point to a file earlier in the ordering, where chance is 50%:

| project | share | dependencies |
|---|---|---|
| django | 42.5% | 3703 |
| flask | 41.1% | 112 |
| requests | 53.4% | 88 |
| tqdm | 14.0% | 100 |

---

## Measured and dropped

Two metrics were measured during this work and are not part of the five rules:

- **Code rhyme** (the share of units ending on their most frequent token): median 50% in code, against 41–53% in random baselines, with a correlation of 0.02 with single-return functions and −0.05 with lines.
- **Neighbourhood lift**: ranged from 0.85× to 75.4× across projects, an 89× spread, and it moved down after a real reorganisation (1.36 → 1.31, 1.23 → 1.16).

---

## Reproducing

The measurement script and the three diffs are not in this repository yet. Open an issue if you want them, or run your own measurement and post the numbers.
