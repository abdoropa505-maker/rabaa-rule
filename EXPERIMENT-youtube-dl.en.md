# Experiment: Rabaa RoleClass on youtube-dl

Idea and project by Abdelrahman Rabaa. December 2026.

English | [العربية](EXPERIMENT-youtube-dl.ar.md)

## The project

`ytdl-org/youtube-dl` — 903 Python files, 3535 functions (3067 in production code, 468 in tests), and the largest file, `extractor/youtube.py`, at 4513 lines.

We picked it because it is the extreme case: more than a thousand extractors, files with thousands of lines, and no layer that separates responsibilities.

## The tool

`roleclass/roleclass.py` — one file, standard library only (`ast` and `fnmatch`), no external dependencies. It classifies every function into six roles: `io`, `logic`, `validate`, `errors`, `cli_output`, `setup`. A function with no evidence is reported as `unclassified` and never guessed.

The tool is experimental. Its limits are written out in `roleclass/README.md` and summarised at the end of this document.

## Final result

| metric | value |
|---|---|
| classified functions in production code | 89.2% |
| unclassified in production code | 10.8% |
| name/body conflicts | 13.7% |
| role distribution in production | io 41.0%, logic 30.6%, validate 8.1%, errors 4.2%, cli 1.4%, setup 3.9% |

## The first bug, and the fix

The first run gave `io` = 7.9%, which is impossible for a downloader.

The cause: 2011 calls in the repository are named as I/O — `self._download_webpage` (793 times), `_download_json` (740), `_download_xml` (89), `urlopen` (40, that is `compat_urllib_request.urlopen`) — and all of them are functions inside the project, so none appears in the rule table of known libraries.

The fix: a general rule on the last segment of a call name. Any name containing `download`, `upload`, `fetch`, `urlopen` or `request_` counts as `io`.

| metric | before the fix | after |
|---|---|---|
| io in production code | 7.9% | 41.0% |
| unclassified in production code | 18.7% | 10.8% |
| calls matched by the rule | — | 2002, of which 6 wrong (about 99.7% correct) |

## The five worst files

| # | file | functions | roles | longest function |
|---|---|---|---|---|
| 1 | `extractor/common.py` | 132 | io 26.5% + logic 40.2%, with validate 17.1% and errors 8.6% | 380 lines |
| 2 | `extractor/youtube.py` | 88 | logic 46.9% + io 21.9%, with errors 14.1% | 817 lines |
| 3 | `YoutubeDL.py` | 68 | the most even mixing (entropy 0.92): logic 35.4% + io 20% + validate 13.9% + errors 13.9% + cli 9.2% + setup 7.7% | 305 lines |
| 4 | `jsinterp.py` | 65 | logic 36.4% + validate 32.7%, with errors 14.5% and setup 12.7% | 567 lines |
| 5 | `swfinterp.py` | 25 | three roles: logic 38.1% + validate 28.6% + setup 23.8% | 397 lines |

Sixth, if you want it: `extractor/bbc.py` — 44 functions, io 39% + logic 43.9%.

`extractor/common.py` is the base class every extractor inherits from, and it holds network fetching, regexes, validation and the error policy in one place.

## One long function

`YoutubeIE._real_extract` — 817 lines. Roles inside it: io 27%, logic 60%, errors 13% (scores: io 12, logic 27, errors 6).

For comparison, `GenericIE._real_extract` at 1253 lines came out io 18%, logic 69%, validate 10%, errors 4%.

## Known limits

- **A data constant read as a function:** `random_user_agent` in `utils.py` is a 1581-line data list; the tool called it `logic` because of `random.choice`.
- **A file that is one giant function:** `parseOpts` (902 lines) came out `cli` at 95% and did not appear as a split candidate, because the file has fewer than eight functions. The tool therefore prints a "biggest single functions" section.
- **Contract raising counted as validation:** in the interpreters, `interpret_statement` came out validate 90 against logic 71.
- **483 functions (13.7%)** were classified by name only, with no evidence from the body.
- **Unknown receivers** (`self._cache.get`) are invisible without type inference, and 30.1% of test functions stayed `unclassified`.

## Effect of the fix on the three earlier projects

| project | io before | io after |
|---|---|---|
| python-diskcache | 13.3% | 14.7% |
| sqlmap | 7.9% | 9.1% |

The unclassified share stayed roughly the same. Tests after the change: `--selftest` 14/14 and `test_roleclass.py` 8/8.
