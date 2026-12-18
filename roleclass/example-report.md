# roleclass report

min-share for mixing = 0.20; roles = io, logic, validate, errors, cli_output, setup

## Summary

| project | files | functions | unclassified | name/ast conflict | io | logic | validate | errors | cli_output | setup |
|---|---|---|---|---|---|---|---|---|---|
| . | 2 | 28 | 0.0% | 14.3% | 5.3% | 52.6% | 21.1% | 0.0% | 21.1% | 0.0% |

## Biggest single functions — .

| lines | role | function |
|---|---|---|
| 72 | validate | `roleclass.py::_ast_scores` |
| 69 | logic | `roleclass.py::analyse_project` |
| 69 | cli_output | `roleclass.py::main` |
| 26 | logic | `roleclass.py::markdown_report` |
| 26 | validate | `test_roleclass.py::test_roles_from_bodies` |
| 25 | logic | `roleclass.py::analyse_function` |
| 20 | io | `roleclass.py::collect_files` |
| 20 | cli_output | `roleclass.py::print_project` |
| 19 | cli_output | `roleclass.py::explain_rules` |
| 18 | validate | `roleclass.py::iter_functions` |

## Split candidates — .

| # | mixing | entropy | functions | longest fn (lines) | file | roles present |
|---|---|---|---|---|---|---|
| 1 | 3 | 0.64 | 19 | 72 | `roleclass.py` | logic, validate, cli_output |
