# Evidence

## The 2.0 test — seven projects

These are the numbers the five published rules were chosen on. Every number comes from a run on the code itself.

### Method

- **Projects:** requests, click, flask, starlette, pluggy, django 4.2, sympy 1.12 — all from their official sources.
- **Unit:** the function.
- **Check:** a static AST check per rule, without running the program.
- **Review:** for each rule, twenty violations reviewed by hand, one by one, judged "real violation" or "false alarm".
- **Precision** = real violations ÷ reviewed.
- **Keep rule:** 70% or more, on at least twenty reviews.

### Projects and numbers

| Project | Files | Functions |
|---|---|---|
| requests | 19 | 268 |
| click | 17 | 562 |
| flask | 24 | 389 |
| starlette | 36 | 528 |
| pluggy | 13 | 105 |
| django 4.2 | 863 | 8,434 |
| sympy 1.12 | 809 | 20,056 |
| **Total** | **1,781** | **30,342** |

### Result per rule

| Rule | Violations | Reviewed | Real | Precision | Verdict |
|---|---|---|---|---|---|
| Return type declared | 222 | 20 | 19 | **95%** | kept |
| Simplify conditions | 101 | 20 | 17 | **85%** | kept |
| Independence | 301 | 20 | 17 | **85%** | kept |
| No silent except | 36 | 20 | 17 | **85%** | kept |
| Early exit | 164 | 20 | 16 | **80%** | kept |
| Reduce central dependency | 18 | 18 | 3 | **17%** | removed |
| Split the function | 6,431 | 20 | 2 | **10%** | removed |
| Split the file | 532 | 20 | 1 | **5%** | removed |

### Why the three removed rules failed

- **Split the function (10%):** the check flags "mixed roles" on any function that validates its input and then computes. That is a normal function body, not two responsibilities — so 6,431 "violations" across seven projects are mostly noise.
- **Split the file (5%):** a file with 204 functions doing one job is counted as "mixing two roles" because one function validates and another computes.
- **Reduce central dependency (17%):** type and compatibility modules (`compat.py`, `typing.py`, `globals.py`) are imported by everyone and are not "shared dumping grounds". The rule itself is sound; no static check tells a legitimate centre from a bad one.

### Are the 1.0 numbers still right?

We went back to sqlmap and measured the published figures again:

| Measure | Published | Measured now |
|---|---|---|
| `cmdLineParser` lines | 1,160 | 1,160 ✓ |
| Functions in the file | 8 | 8 ✓ |
| Functions over 100 lines | 1 | 1 ✓ |
| `lib/core/common.py` lines | 6,111 | 6,111 ✓ |
| Modules importing `common.py` | 85 | 85 ✓ (inside `lib/` excluding `plugins` and `tamper`; 257 of 706 across the whole project) |
| Total cyclomatic complexity | 118 | 123 (4% difference in the decision-point definition) |
| Maximum complexity | 101 | 106 (same difference) |

**Conclusion:** the 1.0 numbers were not built on a wrong measurement. The gaps come from the cyclomatic definition and the import-count scope. What failed is the **automated check** for those rules, not the measurement.

## 1.0 experiments (archived)

The original three experiments on sqlmap and youtube-dl live in the git history at tag `v1.0`.
