# Rabaa Rule — five tested rules

Idea and project by Abdelrahman Rabaa. Version 2.0, December 2026.

[العربية](RULE.ar.md) | English

Examples are written in Python.

---

## How to read this

Version 1.0 was five code-organization rules. We then tested each rule against seven real Python projects. Three rules were removed and three were added.

**The rule for keeping a rule:** anything below 70% precision on a manual review of twenty violations is removed from this repository, not labelled.

| Version 1.0 | Version 2.0 |
|---|---|
| Split the function | **removed** — 10% precision |
| Split the file | **removed** — 5% precision |
| Reduce central dependency | **removed** — 17% precision |
| Simplify conditions | **kept** — 85% precision |
| Independence | **kept** — 85% precision |
| — | **added:** return type declared — 95% |
| — | **added:** no silent except — 85% |
| — | **added:** early exit — 80% |

**How it was measured:** a static AST check on seven projects (requests, click, flask, starlette, pluggy, django, sympy) — 30,342 functions. After each run I reviewed twenty violations by hand per rule. Precision = the share that were real violations.

**The limit that has to be visible:** this is the precision of the **check**, not of the rule as an idea. A removed rule may be perfectly sound; no static check could measure it without flooding the project with noise.

---

## 1. Return type declared

**Rule.** Every public function (not starting with `_`) declares its return type.

**Precision:** 95% (19 of 20) — the highest in this repository.

**Before**

```python
def find_user(users, uid):
    for u in users:
        if u["id"] == uid:
            return u
    return None
```

**After**

```python
def find_user(users: list[dict], uid: int) -> dict | None:
    for u in users:
        if u["id"] == uid:
            return u
    return None
```

**Why.** The declared type prevents the mistake before it happens: the caller knows whether to handle `None`. The check is fully mechanical — `ast.FunctionDef.returns`.

**How to check:** any function without `->` whose name does not start with `_`.

---

## 2. Simplify conditions — branches as data

**Rule.** An `if/elif` chain that only returns constants becomes a dictionary.

**Precision:** 85% (17 of 20).

**Before**

```python
def writer(fmt):
    if fmt == "csv":
        return _csv
    elif fmt == "md":
        return _md
    elif fmt == "html":
        return _html
    else:
        return _plain
```

**After**

```python
WRITERS = {"csv": _csv, "md": _md, "html": _html}

def writer(fmt):
    return WRITERS.get(fmt, _plain)
```

**Why.** The table is visible at a glance and a new branch is one line. **What you lose:** evaluation order. If conditions are checked in priority order, a dict does not express that. Do not apply it to ordered guards.

**How to check:** an `if` with three or more branches, all returning constants.

---

## 3. Independence — do not read another unit's internals

**Rule.** A unit does not read private names (leading `_`) that live in another unit.

**Precision:** 85% (17 of 20).

**Before**

```python
# files.py
class Repo:
    def _connect(self): ...

# report.py
def build(repo):
    repo._connect()      # reading another unit's internals
```

**After**

```python
# files.py
class Repo:
    def connect(self): ...   # declared interface

# report.py
def build(repo):
    repo.connect()
```

**Why.** A leading `_` means "in-house". Reading it from outside ties you to a detail that can change in any release. **What you lose:** inside the same package an internal read is sometimes intended — the manual review is what separates the two.

**How to check:** any `obj._x` or `module._x` where the object comes from an import.

---

## 4. No silent except

**Rule.** No `except` swallows an error without logging it or re-raising.

**Precision:** 85% (17 of 20).

**Before**

```python
try:
    cfg = json.load(open(path))
except Exception:
    pass          # the error is gone and nobody knows
```

**After**

```python
try:
    cfg = json.load(open(path))
except FileNotFoundError:
    cfg = {}      # declared exception, with a reason
except json.JSONDecodeError as e:
    raise ConfigError(f"broken config file: {path}") from e
```

**Why.** `except: pass` turns an error into a mystery an hour later. Whoever catches an exception must say what they did with it. **What you lose:** nothing — the only case that needs a silent swallow is an optional-library probe, and that is written explicitly with a comment.

**How to check:** an `except` with no type, or a body that is only `pass`/`continue`.

---

## 5. Early exit

**Rule.** The condition that stops execution is written early, and the main body stays flat.

**Precision:** 80% (16 of 20).

**Before**

```python
def process(rows):
    if rows:
        if rows[0].get("id"):
            result = []
            for r in rows:
                if r["amount"] > 0:
                    result.append(r["amount"])
            return sum(result)
    return 0
```

**After**

```python
def process(rows):
    if not rows:
        return 0
    if not rows[0].get("id"):
        return 0
    amounts = [r["amount"] for r in rows if r["amount"] > 0]
    return sum(amounts)
```

**Why.** Every nesting level adds a mental state for the reader. Early exits keep the main body in one column. **What you lose:** if the function needs cleanup (open file, lock), the early exit must sit inside `try/finally`.

**How to check:** nesting depth of three levels or more.

---

## When not to apply these

- **Generated code:** every rule fires heavily on generated code and editing it is wasted work.
- **Type and constant modules:** a file with 200 type definitions is not "a unit mixing roles".
- **Hot loops:** an early exit inside a hot loop can cost performance; measure first.
- **Tests:** a rule like "declare the return type" does not matter in a three-line test function.

## Measurement limits

- Precision is measured on a static check, not on an expert verdict for every case in the world.
- The manual review covered twenty violations per rule — a sample, not every violation.
- Seven projects, all open-source Python libraries; application code may differ.
- Every number is reproducible: `EVIDENCE.en.md` holds the table and the versions used.
