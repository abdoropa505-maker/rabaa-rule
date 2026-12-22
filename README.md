# Rabaa Rule — five tested rules

Five code-organization rules, each with a measured precision. Idea and project by Abdelrahman Rabaa.

| # | Rule | Precision |
|---|---|---|
| 1 | Return type declared | 95% |
| 2 | Simplify conditions — branches as data | 85% |
| 3 | Independence — do not read another unit's internals | 85% |
| 4 | No silent except | 85% |
| 5 | Early exit | 80% |

**How these were chosen.** Seven real Python projects (requests, click, flask, starlette, pluggy, django, sympy), 30,342 functions, a static AST check per rule, and a manual review of twenty violations per rule. Anything below 70% precision was removed from this repository — not labelled.

Version 1.0 had five rules. Three of them did not survive the test (split the function 10%, split the file 5%, reduce central dependency 17%) and were removed. Three rules were added.

- [Rules in English](RULE.en.md) · [القواعد بالعربي](RULE.ar.md)
- [Evidence and raw numbers](EVIDENCE.en.md) · [الأدلة](EVIDENCE.ar.md)
- [External reviews of 1.0](REVIEWS.en.md) · [المراجعات](REVIEWS.ar.md)

Every number here is reproducible; the scripts and the versions used are in `EVIDENCE.en.md`.

## License

The rules and their text are **CC BY 4.0**, full text in [LICENSE](LICENSE): use, change and redistribute them with credit to Abdelrahman Rabaa. The scripts and any code here or added later are **Apache-2.0**, full text in [LICENSE-APACHE](LICENSE-APACHE).
