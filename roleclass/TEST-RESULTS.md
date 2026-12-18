# Test results

Raw output of the runs, on 2026-12-18 02:19 UTC, Python 3.10.12, Linux. Nothing here is retyped.

## Self-test

```
$ python3 roleclass.py --selftest
  ok  read_config      got=io           want=io
  ok  compute_mean     got=logic        want=logic
  ok  validate_port    got=validate     want=validate
  ok  retry_call       got=errors       want=errors
  ok  connect_db       got=io           want=io
  ok  save_value       got=logic        want=logic
  ok  save_total       got=logic        want=logic  (conflict=True name=io ast=logic)
  ok  print_summary    got=cli_output   want=cli_output
  ok  setup_logging    got=setup        want=setup
  ok  _merge_dicts     got=logic        want=logic
  ok  weird            got=unclassified want=unclassified
  ok  fetch_url        got=io           want=io
  ok  save_rows        got=io           want=io
  ok  parse_flags      got=logic        want=logic
selftest: PASS
```

## Unit tests

```
$ python3 -m pytest test_roleclass.py -v
============================= test session starts ==============================
platform linux -- Python 3.10.12, pytest-9.2.0, pluggy-1.7.0 -- /usr/bin/python3
collecting ... collected 8 items

test_roleclass.py::test_roles_from_bodies PASSED                         [ 12%]
test_roleclass.py::test_body_beats_name PASSED                           [ 25%]
test_roleclass.py::test_unclassified_is_reported_not_guessed PASSED      [ 37%]
test_roleclass.py::test_shares_sum_to_one_when_classified PASSED         [ 50%]
test_roleclass.py::test_methods_and_nested_functions PASSED              [ 62%]
test_roleclass.py::test_selftest_passes PASSED                           [ 75%]
test_roleclass.py::test_cli_writes_json_and_md PASSED                    [ 87%]
test_roleclass.py::test_empty_directory_exit_code PASSED                 [100%]

============================== 8 passed in 0.02s ===============================
```

## The tool on youtube-dl

| metric | value |
|---|---|
| Python files | 903 |
| functions | 3535 (3067 production, 468 tests) |
| classified in production code | 89.2% |
| unclassified in production code | 10.8% |
| name/body conflicts | 13.7% |

Full run: [../EXPERIMENT-youtube-dl.en.md](../EXPERIMENT-youtube-dl.en.md)

## The tool on the three refactoring projects

| project | files | functions | unclassified | io | logic | validate | errors | cli_output | setup |
|---|---|---|---|---|---|---|---|---|---|
| python-diskcache | 35 | 218 | 26.2% | 14.7% | 29.8% | 10.1% | 11.0% | 0.0% | 9.6% |
| tqdm | 53 | 217 | 18.4% | 13.4% | 28.6% | 12.9% | 10.1% | 4.6% | 12.0% |
| sqlmap | 706 | 4285 | 19.9% | 9.1% | 42.5% | 8.1% | 14.1% | 1.3% | 6.1% |

The io column is from the run after the two rule fixes; the other columns were not re-measured after those fixes.

## The tool on itself

```
$ python3 roleclass.py . --md example-report.md --top 5
files=2  functions=28  unclassified=0 (0.0%)  name/ast conflicts=4 (14.3%)
  production: 19 funcs, unclassified 0.0%  |  tests: 9 funcs, unclassified 0.0%
  role shares (production only): io=  5.3%  logic= 52.6%  validate= 21.1%  errors=  0.0%  cli_output= 21.1%  setup=  0.0%
```

The generated report is in [example-report.md](example-report.md).

---

<div dir="rtl">

# نتائج الاختبار

خرج التشغيل الحقيقي كما هو، في 2026-12-18 02:19 UTC، Python 3.10.12، لينكس. مفيش نص مكتوب بإيد هنا.

- **الفحص الذاتي:** 14/14 نجحت (`selftest: PASS`).
- **اختبارات الوحدة:** 8 نجحت، والأسماء: `test_roles_from_bodies`، `test_body_beats_name`، `test_unclassified_is_reported_not_guessed`، `test_shares_sum_to_one_when_classified`، `test_methods_and_nested_functions`، `test_selftest_passes`، `test_cli_writes_json_and_md`، `test_empty_directory_exit_code`.
- **على youtube-dl:** 903 ملف، 3535 دالة، 89.2% مصنّفة في كود الإنتاج، 10.8% غير مصنّفة، 13.7% تعارض اسم/جسم.
- **على المشاريع التلاتة:** الجدول فوق (عمود io بعد تعديل القواعد، وباقي الأعمدة قبل التعديل).
- **على نفسها:** 28 دالة، صفر غير مصنّف، والتقرير المولّد في `example-report.md`.

</div>
