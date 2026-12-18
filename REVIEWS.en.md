> **Note on version 2.0:** this document describes the 1.0 experiments, when there were five rules. After testing on seven projects, three of those rules were removed (split the function, split the file, reduce central dependency). The measurements below are still valid as measurements — the rules built on them are no longer published in 2.0. The new test table is in [EVIDENCE.en.md](EVIDENCE.en.md).

# Reviews — what v1.0 changed

Three outside models reviewed the rule at version 0.1. Below are their main points, their rating, and what changed in v1.0 because of them. The ratings are theirs; we did not argue with them.

## Gemini — 5/10

**Their points**

- The rules look like Python practice, not a general law: they break on generated code, data modules, functional languages, a monolith, a single file, hot loops, and tests.
- They used the repository's own numbers against it: sqlmap complexity 118 → 139 and edges 804 → 881.
- An internal conflict: rule 3 reduces central dependency, while re-exporting keeps the same centre.
- Rule 4 (a table instead of conditions) loses evaluation order.
- Missing: cycle prevention, layer direction, separating state from computation, a real cohesion measure, a compatibility policy.

**What changed in v1.0**

The "When not to apply" section now lists those cases with the same numbers, and the re-export conflict is written out as point 8 there. Rule 4's entry says what a table loses, and rule 3 and the measurement list now include dependency direction. A cohesion measure and a compatibility policy are not in v1.0; see the last section.

## Claude — 5/10

**Their points**

- In Go, Rust, Java and C++ the unit is the package or the class, not the file, and moving code forces internals to be exposed.
- Dynamic behaviour breaks: reflection, plugins loaded by path, pickle, stack traces, git blame.
- No definitions: "responsibility", "coherent part", "unit".
- No stopping rule, no tests-before-the-change condition, no priority for the code that changes most.
- Rule 5's measure is weak: a cut-up random text scores 62.2%.
- Not new: SRP, Stable Dependencies, Fowler, Law of Demeter, in one page. What is new is the number and the measurement protocol.

**What changed in v1.0**

Working definitions are now at the top (unit, responsibility, cohesion, and what counts as a success), and the unit is defined per language rather than as "the file". There is a stopping rule. The 62.2% text result stays next to rule 5's table so the baseline is visible. The header now says these are refactoring principles and the new part is the measurement protocol. Tests-before-the-change and change-frequency priority are not in v1.0.

## ChatGPT — 7/10

**Their points**

- Strongest part: separating a change of shape from a change of behaviour, and measuring before and after.
- Weakest part: we measure shape better than the cost of maintenance.
- Missing: cohesion matters more than size, dependency direction rather than count, performance, how many files you must read to change one feature, the cost of any layer.
- "Literal move" is too strict; "preserve observable behaviour" is more accurate.
- Suggested one general principle above the five.

**What changed in v1.0**

The general principle is now first. "Literal move" became "preserve observable behaviour, and change no logic unrelated to the change". The measurements now include the files you must read to change one feature, the cost of the layers, performance on a hot path, and dependency direction.

## What did not change

- **No cohesion measure.** The only one here is the share of vocabulary that stays inside a unit, and the 62.2% baseline weakens it.
- **No compatibility policy.**
- **No tests-before-the-change rule.**
- **No change-frequency priority.**
