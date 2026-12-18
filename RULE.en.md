# The Rabaa Rule — the five rules in detail

Idea and project by Abdelrahman Rabaa. Version 1.0, December 2026.

English | [العربية](RULE.ar.md)

The examples below are written for Python. The rules are about units and dependencies, so they apply to other languages in the same shape.

---

## How this is meant to be read

These are refactoring principles, not universal laws. Version 1.0 collects what the experiments supported and what they did not. The new part is the measurement protocol.

**The general principle.** Change the structure only when the result lowers the cost of understanding, changing, testing or extending it, without adding complexity or slowing it down. If you cannot measure the improvement, do not make the change.

**Working definitions**

- **Unit** — the file, function or package, depending on the language.
- **Responsibility** — one reason to change, taken from the project itself: its help sections, its option groups, its public API.
- **Cohesion** — the share of symbols that are used together.
- **When a rule counts as a success** — by the measurements below, before and after, on the same project.

**When to stop.** Leave it as it is when a large unit is already cohesive. One cohesive unit is better than five artificial ones, and every added layer carries a maintenance cost.

## Measurements

Run before and after, on the same clone:

- lines in the largest file, lines in the longest function
- cyclomatic complexity: max, mean, total; decision points
- number of functions and files, lines in the project
- dependency edges, modules importing one file, and the direction of the dependencies: no cycles, and layers that point one way
- how many files you have to read to change one feature
- the cost of the layers the change adds
- performance on a hot path, when the change touches one
- test results, and a byte comparison of program output

---

## 1. Split the function

**The rule.** A function that carries more than one responsibility is split by responsibility, not by line count. The responsibilities come from the project itself: its help sections, its option groups, its public API.

**Before**

```python
def build_report(rows, path, fmt):
    clean = [r for r in rows if r["amount"] is not None]
    by_month = {}
    for r in clean:
        by_month[r["month"]] = by_month.get(r["month"], 0) + r["amount"]
    if fmt == "csv":
        text = "month,total\n" + "\n".join(f"{m},{v}" for m, v in by_month.items())
    elif fmt == "md":
        text = "| month | total |\n|---|---|\n" + "\n".join(
            f"| {m} | {v} |" for m, v in by_month.items())
    else:
        text = "\n".join(f"{m}: {v}" for m, v in by_month.items())
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return sum(by_month.values())
```

**After**

```python
def _clean(rows):
    return [r for r in rows if r["amount"] is not None]

def _sum_by_month(rows):
    by_month = {}
    for r in rows:
        by_month[r["month"]] = by_month.get(r["month"], 0) + r["amount"]
    return by_month

def _as_csv(by_month):
    return "month,total\n" + "\n".join(f"{m},{v}" for m, v in by_month.items())

def _as_md(by_month):
    return "| month | total |\n|---|---|\n" + "\n".join(
        f"| {m} | {v} |" for m, v in by_month.items())

def _as_plain(by_month):
    return "\n".join(f"{m}: {v}" for m, v in by_month.items())

_FORMATS = {"csv": _as_csv, "md": _as_md}

def _write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def build_report(rows, path, fmt):
    by_month = _sum_by_month(_clean(rows))
    text = _FORMATS.get(fmt, _as_plain)(by_month)
    _write(path, text)
    return sum(by_month.values())
```

The five responsibilities are now visible by name: clean, aggregate, format, choose format, write.

**Measured, sqlmap.** `cmdLineParser` in `lib/parse/cmdline.py` was one function of 1160 lines. Its responsibilities were read from the tool's own `--help`: 16 option groups, plus general options, hidden options, the help formatter and argv processing, so 20 functions and one `_build_parser` that calls them in order.

| | before | after |
|---|---|---|
| lines in the function | 1160 | 32 |
| longest function in the file | 1160 | 214 |
| functions in the file | 8 | 29 |
| total complexity | 118 | 139 |
| mean complexity per function | 14.75 | 4.79 |
| max complexity | 101 | 86 |
| functions over 100 lines | 1 | 4 |
| lines in the file | 1257 | 1308 |

The move was literal: the same statements, four spaces less indentation, no logic line changed. `--help` stayed byte-identical apart from the ASCII banner that changes on every run, seven argv cases produced the same arguments, `--smoke-test` passed, and the count of `add_argument` calls stayed 275.

**Note.** The total complexity rose by 21, and the number of new functions is 21.

---

## 2. Split the file

**The rule.** A file that holds more than one coherent part becomes more than one file. Preserve observable behaviour, and change no logic unrelated to the change; import paths, visibility and initialisation may change.

**Before**

```
tqdm/std.py          1534 lines: errors, formatting, the progress bar itself
```

**After**

```
tqdm/_errors.py      the exceptions
tqdm/_format.py      number and time formatting
tqdm/std.py          the progress bar, importing the two above
```

Callers did not change: the public names stay importable from the same place.

**Measured, tqdm**

| | before | after |
|---|---|---|
| largest file | 1534 | 1107 |
| longest function | 200 | 181 |
| max complexity | 52 | 40 |
| functions over 100 lines | 4 | 3 |
| functions over 50 lines | 14 | 16 |
| tests | 201 passed | 201 passed |

`format_meter` output was identical character for character in six cases.

**Measured, python-diskcache.** `core.py` held constants, on-disk layout and the cache itself.

| | before | after |
|---|---|---|
| largest file | 2456 | 2151 |
| files | 7 | 9 |
| lines in the project | 5407 | 5470 |
| tests | 249 passed | 249 passed |

Two lines in the tests changed: `mock.patch("diskcache.core.open")` became `mock.patch("diskcache.disk.open")` because `open` moved with the code. Every old name is still importable from `diskcache.core`.

---

## 3. Reduce central dependency

**The rule.** When most modules import one file, the parts they share move to where they belong, and the modules import from there. The number of importers is not the only measure: dependencies must not form cycles, and layers must point one way.

**Before**

```python
# in twelve modules
from core import SETTINGS, CacheError, Cache
```

**After**

```python
# const.py holds SETTINGS, errors.py holds CacheError, core.py holds Cache
from const import SETTINGS
from errors import CacheError
from core import Cache
```

`core.py` re-exports the old names, so nothing that imported them breaks.

**Measured, sqlmap.** `lib/core/common.py` was imported by 85 modules.

| | before | after |
|---|---|---|
| modules importing `common.py` | 85 | 15 |
| lines in `common.py` | 6111 | 4822 |
| dependency edges in the project | 804 | 881 |

**Measured, python-diskcache.** Five of seven modules imported `core.py`; after the split, three did.

---

## 4. Simplify the conditions

**The rule.** Moving branches into another function does not remove them. Where the shape allows it, branches are rewritten as data: a table or a dispatch map instead of a chain of conditions.

**Before**

```python
def status_text(code):
    if code >= 500:
        return "server error"
    elif code >= 400:
        return "client error"
    elif code >= 300:
        return "redirect"
    return "ok"
```

**After**

```python
_BANDS = ((500, "server error"), (400, "client error"), (300, "redirect"))

def status_text(code):
    for floor, text in _BANDS:
        if code >= floor:
            return text
    return "ok"
```

Three decision points became one, and a new band is one line of data.

**Measured, sqlmap.** The argv processing kept 86 branches after the split. Of 46 conditions in that part, 8 could be replaced by rules. Project-wide, decision points went from 110 to 102, and max complexity in the argv part from 86 to 26.

**Measured, python-diskcache.** `check` had complexity 25 and was split into three functions; max complexity went from 25 to 20, and decision points across the project stayed at 454.

---

## 5. Keep units independent

**The rule.** A unit does not expose its internals, and does not read another unit's internals.

**Before**

```python
from store import _index

def keys(store):
    return list(store._index)
```

**After**

```python
def keys(store):
    return store.keys()

# in store
def keys(self):
    return list(self._index)
```

**How it is measured.** The share of the unit's vocabulary (names, words) that does not appear outside the unit. Measured on projects and, for comparison, on a text divided into 114 units:

| corpus | share of vocabulary that stays inside the unit |
|---|---|
| django | 58.1% |
| sqlmap | 61.4% |
| a text of 114 units | 62.2% |
| requests | 66.2% |
| tqdm | 70.6% |
| redis | 71.9% |

**Measured, python-diskcache.** The details live in `const.py` and `disk.py`, and `core.py` re-exports them: five modules imported the central file before, three after.

---

## When not to apply

1. **Generated code.** The split is erased on the next generation, and the diff becomes noise.
2. **Data modules.** Schemas, migrations, codecs and enforced tables stay large and flat. Splitting them adds a layer without lowering coupling.
3. **Functional languages.** The rules come from Python practice. Splitting by responsibility and hiding internals run against composition and pattern matching.
4. **A large monolith.** A literal move that does not change the boundaries leaves the central units where they are and adds edges. In sqlmap the edges went from 804 to 881, and total complexity from 118 to 139.
5. **A single file or a small script.** Splitting adds steps and fragility in import paths for no gain.
6. **Hot performance loops.** An extra layer, or a lookup in a dispatch table, costs.
7. **Tests and fixtures.** They cross unit boundaries on purpose. In python-diskcache the literal move broke `mock.patch`, and two test lines had to change.
8. **A conflict that has to be said.** Re-exporting to keep the old names preserves the same centre that rule 3 tries to reduce. If the goal is less central dependency, the old names have to be removed, not shimmed.
9. **Rule 4 is not for every case.** A table loses the evaluation order and the coverage check that `if`/`match` gives you.
10. **The point.** The value is in measuring before and after and reverting when it gets worse, not in applying the five rules literally.

## What the rule does not cover

- It does not fix bugs.
- It does not change what the program does.
- A small flat project offers few units to measure: requests has 17 units, and measured 0.85 on the neighbourhood metric that was dropped later.
- Not every condition can be written as data: 8 of 46 in the sqlmap experiment.

The numbers for all of this are in [EVIDENCE.en.md](EVIDENCE.en.md).
