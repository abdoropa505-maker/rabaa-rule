# The Rabaa Rule

**The Rabaa Rule — a five-part rule for organizing code. Idea and project by Abdelrahman Rabaa.**

Arabic: [README.ar.md](README.ar.md)

Version 0.1 · December 2026 · Published for trial and evaluation

## The five rules

**1. Split the function.**
A function that carries more than one responsibility is split by responsibility, not by line count. The list of responsibilities comes from the project itself (help sections, CLI option groups, public API), not from the person doing the split.

**2. Split the file.**
A file that holds more than one coherent part becomes more than one file. The code moves as it is: no line of logic changes during the move.

**3. Reduce central dependency.**
When most modules import one file, the parts they share move to where they belong, and the modules import from there instead.

**4. Simplify the conditions.**
Moving branches into another function does not remove them. Where the shape allows it, branches are rewritten as data: a table or a dispatch map instead of a chain of conditions.

**5. Keep units independent.**
A unit does not expose its internals, and does not read another unit's internals.

## How it is measured

Every change is measured before and after with the same script, on the same project:

- lines in the largest file, lines in the longest function
- cyclomatic complexity: maximum, mean, total; decision points
- number of functions and files
- dependency edges, and how many modules import one file
- test results, and a byte comparison of program output before and after

Before and after are reported together, including the numbers that got worse.

## The three experiments

| | sqlmap | tqdm | python-diskcache |
|---|---|---|---|
| Largest file (lines) | 1257 → 1308 | 1534 → 1107 | 2456 → 2151 |
| Longest function (lines) | 1160 → 32 | 200 → 181 | 172 → 131 |
| Max complexity | 101 → 86 after the split, 26 after simplifying the conditions | 52 → 40 | 25 → 20 |
| Total complexity | 118 → 139 | not measured | 688 → 694 |
| Decision points | 110 → 102 | not measured | 454 → 454 |
| Modules importing the central file | 85 → 15 | not measured | 5 → 3 |
| Tests | 123 cases, 0 differences | 201 → 201 | 249 → 249 |

Full tables, the verification steps and the numbers that got worse: [EVIDENCE.en.md](EVIDENCE.en.md).

## The tool — Rabaa RoleClass

`roleclass/` holds a single-file Python tool that classifies every function by the role it plays — `io`, `logic`, `validate`, `errors`, `cli_output`, `setup` — and points at the files that mix too many roles. On youtube-dl it classified 89.2% of production functions and left 10.8% unclassified. The tool is experimental: its limits are in `roleclass/README.md`, and the full run is in [EXPERIMENT-youtube-dl.en.md](EXPERIMENT-youtube-dl.en.md).

## Try it on your project

1. **Measure first.** Run the measurement on the code as it is and keep the output.
2. **Pick the largest unit**, a file or a function, and write down its responsibilities from the project itself.
3. **Move code literally.** No logic changes in the same step.
4. **Run the tests** and compare program output before and after.
5. **Simplify conditions as a separate step**, then measure again.
6. **Report before and after.** Keep what improved and revert what did not.

## What is in this repository

- `README.md` / `README.ar.md` — this page
- `RULE.en.md` / `RULE.ar.md` — each rule with a before/after example
- `EVIDENCE.en.md` / `EVIDENCE.ar.md` — the three experiments, the full tables, the verification, and what did not improve
- `roleclass/` — the Rabaa RoleClass tool: `roleclass.py`, `README.md`, `README.ar.md`, `test_roleclass.py`
- `EXPERIMENT-youtube-dl.en.md` / `EXPERIMENT-youtube-dl.ar.md` — the tool run on youtube-dl
- `LICENSE` — CC BY 4.0

## License

© 2026 Abdelrahman Rabaa.

The documents in this repository are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0): you can copy, share and adapt them, including commercially, as long as you credit the author, Abdelrahman Rabaa, and link to this repository.

Code samples in the documents are under the MIT license.

## Feedback

Open an issue on this repository with what you measured on your own project, before and after. Results that contradict the rule are as useful as results that support it.
