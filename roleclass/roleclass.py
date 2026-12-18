#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
roleclass — classify every Python function by the *role* it plays in the code.

Roles
-----
io          reading/writing files, network, database, process or socket I/O
logic       computation, transformation, data structure work
validate    input/state validation, guards, assertions, type checks
errors      exception handling, retries, fallbacks, cleanup on failure
cli_output  user-facing output: print/log/CLI wiring/progress/prompts
setup       configuration, environment, registration, wiring of defaults

Every function gets a score per role from three independent sources:

  1. NAME rules   — regexes on the function name (snake_case tokens), weight 1 or 2
  2. AST rules    — calls made inside the body (dotted-name patterns), attribute
                    accesses, node kinds (try/except/raise/assert/loops/...),
                    decorators. Weights 1-3.
  3. Nothing else — no machine learning, no imports of the analysed project.

Decision rule: the *body* wins whenever it carries any AST/decorator signal;
the function name decides only when the body is silent (a thin wrapper that
just forwards to another call). The normalised combined score vector is the
function's role profile, and a function whose name role and body role disagree
is flagged as a name/ast conflict. A function whose score is zero in every role is
reported as UNCLASSIFIED (the tool never guesses silently).

Per file the tool reports the role shares (by function count), a *mixing*
score (how many roles hold at least --min-share of the file's functions), a
normalised entropy, and ranks files that look like split candidates.

Usage
-----
    python roleclass.py PATH [PATH ...] [options]

    --min-share 0.20     share of functions a role needs to count toward mixing
    --top 10             how many split candidates to print per project
    --json OUT.json      machine-readable dump (functions + files + rules)
    --md OUT.md          markdown report
    --explain-rules      print the rule table and exit
    --include-tests      keep files under tests/ and test_*.py in the ranking
    --max-file-bytes N   skip files larger than N bytes (default 400000)
    --quiet              no console tables
    --selftest           run the built-in rule self-test and exit

Exit codes: 0 ok, 2 bad usage, 3 nothing parsed.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

__version__ = "1.0.0"

ROLES: Tuple[str, ...] = ("io", "logic", "validate", "errors", "cli_output", "setup")

# tie-break order: the more specific / more actionable role wins a tie,
# "logic" is the catch-all so it comes last.
ROLE_PRIORITY: Tuple[str, ...] = ("io", "validate", "errors", "cli_output", "setup", "logic")

UNCLASSIFIED = "unclassified"

# ---------------------------------------------------------------------------
# 1) rule tables (this is the documented rule set; --explain-rules prints it)
# ---------------------------------------------------------------------------

# name rules: (role, weight, regex on the lower-cased function name)
NAME_RULES: Tuple[Tuple[str, int, str], ...] = (
    # ---- io
    ("io", 2, r"(^|_)(read|write|load|save|dump|open|close|fetch|download|upload|"
              r"request|connect|disconnect|query|execute|commit|rollback|cursor|socket|"
              r"send|recv|recvfrom|stream|file|files|path|paths|mkdir|unlink|remove|"
              r"delete|rename|copy|move|listdir|walk|glob|url|http|api|endpoint|db|"
              r"database|sql|sqlite|postgres|redis|pickle|csv|serialize_to|persist|"
              r"flush|store|retrieve|put_file|get_file|readlines|writelines)($|_)"),
    # ---- logic (strong tokens)
    ("logic", 2, r"(^|_)(calc|calculate|compute|parse|encode|decode|transform|convert|"
                 r"merge|sort|filter|reduce|hash|normalize|compare|diff|score|count|"
                 r"sum|size|length|split|join|format|apply|resolve|expand|collapse|fit|"
                 r"predict|evaluate|rank|group|bucket|compress|decompress|pack|unpack|"
                 r"clamp|serialize|deserialize|aggregate|merge_sort|to_dict|from_dict|"
                 r"to_json|from_json|as_dict|as_tuple)($|_)"),
    # ---- logic (weak/generic tokens)
    ("logic", 1, r"(^|_)(get|set|update|add|incr|decr|inc|dec|next|prev|find|search|"
                 r"match|replace|strip|lower|upper|title|key|keys|value|values|item|"
                 r"items|build|make|create|new|copy_of|index|slice|reverse)($|_)"),
    # ---- validate
    ("validate", 2, r"(^|_)(valid|validate|verify|check|assert|ensure|require|must|"
                    r"guard|sanitize|coerce|allow|permit|within|in_range|acceptable|"
                    r"conform|satisf|is_valid|is_ok|is_none|is_empty|isinstance|"
                    r"should|can|has|is)($|_)"),
    # ---- errors
    ("errors", 2, r"(^|_)(handle|except|error|err|retry|fallback|recover|catch|safe|"
                  r"wrap|on_error|cleanup|finally|tolerate|suppress|ignore|graceful|"
                  r"fallback_to|reraise|bail)($|_)"),
    # ---- cli / output
    ("cli_output", 2, r"(^|_)(print|show|display|echo|log|warn|warning|info|debug|"
                       r"usage|help|main|cli|prompt|ask|input|menu|report|banner|"
                       r"header|table|pbar|progress|tqdm|notify|message|render|emit|"
                       r"output|say|announce|summary|describe|dump_str|pretty)($|_)"),
    # ---- setup
    ("setup", 2, r"(^|_)(setup|set_up|init|initialize|configure|config|configured|"
                 r"settings|register|install|uninstall|bootstrap|reset|default|"
                 r"defaults|env|environ|patch|fixture|prepare|wire|bind|attach|"
                 r"__init__|__post_init__|__enter__|__exit__|__setstate__)($|_)"),
)

# call rules: (role, weight, fnmatch pattern on the dotted call name)
CALL_RULES: Tuple[Tuple[str, int, str], ...] = (
    # ---- io
    ("io", 3, "open"), ("io", 3, "io.open"), ("io", 3, "os.open"),
    ("io", 3, "os.read"), ("io", 3, "os.write"), ("io", 3, "os.remove"),
    ("io", 3, "os.unlink"), ("io", 3, "os.rename"), ("io", 3, "os.mkdir"),
    ("io", 3, "os.makedirs"), ("io", 3, "os.listdir"), ("io", 3, "os.scandir"),
    ("io", 3, "os.walk"), ("io", 2, "os.stat"), ("io", 2, "os.path.exists"),
    ("io", 2, "os.path.getsize"), ("io", 2, "os.path.isdir"), ("io", 2, "os.path.isfile"),
    ("io", 3, "shutil.*"), ("io", 3, "*.read_text"), ("io", 3, "*.write_text"),
    ("io", 3, "*.read_bytes"), ("io", 3, "*.write_bytes"), ("io", 3, "*.iterdir"),
    ("io", 3, "*.glob"), ("io", 3, "*.rglob"), ("io", 3, "*.open"),
    ("io", 3, "json.load"), ("io", 3, "json.dump"), ("io", 3, "pickle.load"),
    ("io", 3, "pickle.dump"), ("io", 3, "shelve.open"), ("io", 3, "sqlite3.connect"),
    ("io", 3, "*.execute"), ("io", 3, "*.executemany"), ("io", 3, "*.fetchone"),
    ("io", 3, "*.fetchall"), ("io", 3, "*.fetchmany"), ("io", 3, "*.commit"),
    ("io", 2, "*.rollback"), ("io", 2, "*.cursor"), ("io", 3, "requests.*"),
    ("io", 3, "urllib.request.*"), ("io", 3, "http.client.*"), ("io", 3, "socket.*"),
    ("io", 3, "ftplib.*"), ("io", 3, "smtplib.*"), ("io", 3, "boto3.*"),
    ("io", 3, "redis.*"), ("io", 3, "psycopg2.*"), ("io", 3, "pymysql.*"),
    ("io", 3, "sqlalchemy.*"), ("io", 3, "aiohttp.*"), ("io", 3, "httpx.*"),
    ("io", 3, "subprocess.*"), ("io", 3, "os.popen"), ("io", 3, "os.system"),
    ("io", 3, "tempfile.*"), ("io", 3, "gzip.open"), ("io", 3, "bz2.open"),
    ("io", 3, "lzma.open"), ("io", 3, "tarfile.open"), ("io", 3, "zipfile.*"),
    ("io", 3, "csv.reader"), ("io", 3, "csv.writer"), ("io", 3, "csv.DictReader"),
    ("io", 3, "csv.DictWriter"), ("io", 3, "sys.stdin.read"), ("io", 3, "sys.stdin.readline"),
    # ---- logic
    ("logic", 2, "sorted"), ("logic", 2, "sum"), ("logic", 1, "min"), ("logic", 1, "max"),
    ("logic", 1, "len"), ("logic", 1, "abs"), ("logic", 1, "round"), ("logic", 2, "divmod"),
    ("logic", 1, "map"), ("logic", 1, "filter"), ("logic", 1, "zip"), ("logic", 1, "enumerate"),
    ("logic", 2, "itertools.*"), ("logic", 2, "functools.reduce"), ("logic", 3, "math.*"),
    ("logic", 3, "statistics.*"), ("logic", 3, "hashlib.*"), ("logic", 3, "json.loads"),
    ("logic", 3, "json.dumps"), ("logic", 3, "base64.*"), ("logic", 3, "zlib.*"),
    ("logic", 3, "struct.*"), ("logic", 2, "re.compile"), ("logic", 2, "re.match"),
    ("logic", 2, "re.search"), ("logic", 2, "re.sub"), ("logic", 2, "re.findall"),
    ("logic", 2, "re.split"), ("logic", 1, "int"), ("logic", 1, "float"), ("logic", 1, "str"),
    ("logic", 1, "bool"), ("logic", 1, "bytes"), ("logic", 1, "list"), ("logic", 1, "dict"),
    ("logic", 1, "set"), ("logic", 1, "tuple"), ("logic", 1, "any"), ("logic", 1, "all"),
    ("logic", 1, "repr"), ("logic", 1, "hash"), ("logic", 1, "format"), ("logic", 1, "ord"),
    ("logic", 1, "chr"), ("logic", 1, "hex"), ("logic", 1, "bin"), ("logic", 1, "oct"),
    ("logic", 2, "random.*"),
    # ---- validate
    ("validate", 3, "isinstance"), ("validate", 2, "issubclass"), ("validate", 1, "callable"),
    ("validate", 2, "hasattr"), ("validate", 3, "re.fullmatch"), ("validate", 2, "math.isfinite"),
    ("validate", 2, "numbers.*"),
    # ---- errors
    ("errors", 2, "sys.exc_info"), ("errors", 3, "traceback.*"),
    ("errors", 3, "contextlib.suppress"), ("errors", 3, "logging.exception"),
    ("errors", 3, "logger.exception"), ("errors", 2, "warnings.warn"),
    # ---- cli / output
    ("cli_output", 3, "print"), ("cli_output", 3, "pprint.pprint"), ("cli_output", 3, "input"),
    ("cli_output", 3, "logging.debug"), ("cli_output", 3, "logging.info"),
    ("cli_output", 3, "logging.warning"), ("cli_output", 3, "logging.error"),
    ("cli_output", 3, "logging.critical"), ("cli_output", 3, "sys.stdout.write"),
    ("cli_output", 3, "sys.stderr.write"), ("cli_output", 3, "click.echo"),
    ("cli_output", 3, "click.secho"), ("cli_output", 3, "click.prompt"),
    ("cli_output", 3, "click.confirm"), ("cli_output", 3, "click.progressbar"),
    ("cli_output", 3, "tqdm.tqdm"), ("cli_output", 2, "tqdm.*"), ("cli_output", 2, "rich.*"),
    ("cli_output", 3, "*.add_argument"), ("cli_output", 3, "*.add_option"),
    # ---- setup
    ("setup", 3, "os.getenv"), ("setup", 2, "os.environ.get"), ("setup", 3, "configparser.*"),
    ("setup", 3, "argparse.ArgumentParser"), ("setup", 3, "logging.basicConfig"),
    ("setup", 3, "warnings.filterwarnings"), ("setup", 3, "sys.path.append"),
    ("setup", 3, "importlib.*"), ("setup", 3, "pkg_resources.*"), ("setup", 2, "*.setdefault"),
    ("setup", 2, "setattr"),
)

# attribute-access rules: (role, weight, attribute name)
ATTR_RULES: Tuple[Tuple[str, int, str], ...] = (
    ("io", 2, "read"), ("io", 2, "readlines"), ("io", 2, "read_bytes"),
    ("io", 2, "write"), ("io", 2, "writelines"), ("io", 2, "write_bytes"),
    ("io", 3, "fetchone"), ("io", 3, "fetchall"), ("io", 3, "execute"),
    ("io", 2, "commit"), ("io", 2, "send"), ("io", 2, "sendall"), ("io", 2, "recv"),
    ("cli_output", 2, "stdout"), ("cli_output", 2, "stderr"),
)

# substring rules on the *last segment* of a call/attribute name: catches library-specific
# wrappers such as self._download_webpage(...) or compat_urllib_request.urlopen(...)
# that no dotted-name pattern can enumerate. (role, weight, substrings)
SUBSTR_RULES: Tuple[Tuple[str, int, Tuple[str, ...]], ...] = (
    ("io", 2, ("download", "upload", "fetch", "urlopen", "urlretrieve", "request_",
               "_request", "recvfrom", "sendall")),
    ("cli_output", 2, ("write_line", "writeln")),
)

# decorator rules: (role, weight, fnmatch pattern on the decorator dotted name)
DECO_RULES: Tuple[Tuple[str, int, str], ...] = (
    ("cli_output", 3, "click.command"), ("cli_output", 3, "click.option"),
    ("cli_output", 3, "click.argument"), ("cli_output", 3, "typer.*"),
    ("setup", 3, "pytest.fixture"), ("setup", 3, "fixture"), ("setup", 2, "dataclass"),
    ("logic", 1, "property"), ("logic", 1, "cached_property"),
    ("errors", 2, "contextmanager"),
)

# node-kind rules: (role, weight, node kind) — counted once per function unless noted
NODE_RULES: Tuple[Tuple[str, int, str], ...] = (
    ("errors", 3, "Try"), ("errors", 3, "ExceptHandler"), ("errors", 2, "Finally"),
    ("validate", 3, "Assert"), ("validate", 2, "isinstance_call"),
    ("setup", 2, "Global"), ("setup", 3, "environ_write"),
    ("logic", 1, "comprehension"), ("logic", 1, "loop"),
)

#: exceptions that signal *validation* when raised directly
VALIDATION_EXC = {
    "ValueError", "TypeError", "KeyError", "IndexError", "AssertionError",
    "AttributeError", "NotImplementedError", "ZeroDivisionError",
}

TEST_PATH_RE = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$", re.I)

DEFAULT_EXCLUDE_DIRS = {
    ".git", ".hg", ".svn", "build", "dist", "node_modules", "__pycache__",
    ".tox", ".nox", ".venv", "venv", "env", "site-packages", ".eggs", ".mypy_cache",
    ".pytest_cache", "docs", "doc", "examples", "benchmarks",
}


# ---------------------------------------------------------------------------
# 2) AST helpers
# ---------------------------------------------------------------------------

def dotted_name(node: ast.AST) -> str:
    """Return 'a.b.c' for a Name/Attribute chain, else ''."""
    parts: List[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return ""


def decorator_name(node: ast.AST) -> str:
    if isinstance(node, ast.Call):
        return dotted_name(node.func)
    return dotted_name(node)


def _match_any(dotted: str, patterns: Sequence[Tuple[str, int, str]]) -> List[Tuple[str, int]]:
    hits = []
    for role, weight, pat in patterns:
        if fnmatch.fnmatchcase(dotted, pat):
            hits.append((role, weight))
    return hits


@dataclass
class FunctionInfo:
    path: str
    qualname: str
    name: str
    lineno: int
    n_lines: int
    role: str
    scores: Dict[str, float]
    shares: Dict[str, float]
    name_role: str
    ast_role: str
    conflict: bool
    unclassified: bool
    signals: Dict[str, List[str]] = field(default_factory=dict)


def _name_scores(name: str) -> Tuple[Dict[str, float], List[str]]:
    low = name.lower()
    scores = {r: 0.0 for r in ROLES}
    why: List[str] = []
    for role, weight, pat in NAME_RULES:
        if re.search(pat, low):
            scores[role] += weight
            why.append(f"name:{role}+{weight}")
    for role in ROLES:                      # cap name evidence so a long name cannot dominate
        scores[role] = min(scores[role], 4.0)
    return scores, why


def _ast_scores(node: ast.AST) -> Tuple[Dict[str, float], List[str]]:
    scores = {r: 0.0 for r in ROLES}
    why: List[str] = []
    counts: Dict[str, int] = {}
    for sub in ast.walk(node):
        t = type(sub).__name__
        counts[t] = counts.get(t, 0) + 1
        if isinstance(sub, ast.Call):
            d = dotted_name(sub.func)
            if d:
                for role, w in _match_any(d, CALL_RULES):
                    scores[role] += w
                    why.append(f"call:{d}+{w}")
            if d.split(".")[-1] == "isinstance":
                scores["validate"] += 2
                why.append("call:isinstance+2")
            last = d.split(".")[-1].lower()
            for role, w, subs in SUBSTR_RULES:
                if any(sub in last for sub in subs):
                    scores[role] += w
                    why.append(f"call-substr:{last}+{w}")
        elif isinstance(sub, ast.Attribute):
            for role, w, attr in ATTR_RULES:
                if sub.attr == attr:
                    scores[role] += w
                    why.append(f"attr:.{attr}+{w}")
            low = sub.attr.lower()
            for role, w, subs in SUBSTR_RULES:
                if any(x in low for x in subs):
                    scores[role] += w
                    why.append(f"attr-substr:.{low}+{w}")
        elif isinstance(sub, ast.Raise):
            exc = dotted_name(sub.exc.func) if isinstance(sub.exc, ast.Call) else dotted_name(sub.exc or ast.Name(id=""))
            short = exc.split(".")[-1]
            if short in VALIDATION_EXC:
                scores["validate"] += 2
                why.append(f"raise:{short}+2")
            else:
                scores["errors"] += 2
                why.append("raise+2")
        elif isinstance(sub, ast.Global):
            scores["setup"] += 2
            why.append("global+2")
        elif isinstance(sub, ast.Assign):
            for tgt in sub.targets:
                d = dotted_name(tgt) if not isinstance(tgt, ast.Subscript) else dotted_name(tgt.value)
                if d.startswith("os.environ") or d == "sys.path":
                    scores["setup"] += 3
                    why.append("environ/sys.path write+3")
    if counts.get("comprehension", 0) or counts.get("ListComp", 0) or counts.get("DictComp", 0) \
            or counts.get("GeneratorExp", 0) or counts.get("SetComp", 0):
        scores["logic"] += 1
        why.append("comprehension+1")
    if counts.get("For", 0) + counts.get("While", 0) >= 1:
        scores["logic"] += 1
        why.append("loop+1")
    comp = sum(counts.get(k, 0) for k in ("BinOp", "AugAssign", "Compare", "BoolOp", "UnaryOp"))
    if comp >= 1 and counts.get("Call", 0) == 0:
        scores["logic"] += 3
        why.append("pure-arithmetic(no calls)+3")
    if counts.get("BinOp", 0) + counts.get("AugAssign", 0) >= 3:
        scores["logic"] += 1
        why.append("binops>=3+1")
    if counts.get("ExceptHandler", 0):
        scores["errors"] += 2
        why.append("except+2")
    if counts.get("Assert", 0):
        scores["validate"] += 3
        why.append("assert+3")
    for role, weight, kind in DECO_RULES:
        pass  # decorators handled by the caller (needs the decorator list)
    return scores, why


def _decorator_scores(decorators: Sequence[ast.AST]) -> Tuple[Dict[str, float], List[str]]:
    scores = {r: 0.0 for r in ROLES}
    why: List[str] = []
    for d in decorators:
        name = decorator_name(d)
        if not name:
            continue
        for role, w in _match_any(name, DECO_RULES):
            scores[role] += w
            why.append(f"deco:{name}+{w}")
    return scores, why


def _pick_role(scores: Dict[str, float]) -> str:
    best = max(scores.values())
    if best <= 0:
        return UNCLASSIFIED
    for role in ROLE_PRIORITY:
        if scores.get(role, 0.0) == best:
            return role
    return UNCLASSIFIED


def analyse_function(fn: ast.AST, path: str, qualname: str, src_lines: int) -> FunctionInfo:
    name = getattr(fn, "name", "<lambda>")
    ns, nw = _name_scores(name)
    as_, aw = _ast_scores(fn)
    ds, dw = _decorator_scores(getattr(fn, "decorator_list", []))
    total = {r: ns[r] + as_[r] + ds[r] for r in ROLES}
    s = sum(total.values())
    shares = {r: (total[r] / s if s else 0.0) for r in ROLES}
    # decision rule: the body wins whenever it carries any signal; the name only
    # decides when the body is silent (a wrapper that just forwards a call).
    code = {r: as_[r] + ds[r] for r in ROLES}
    role = _pick_role(code) if sum(code.values()) > 0 else _pick_role(ns)
    name_role = _pick_role(ns)
    ast_role = _pick_role(as_)
    conflict = bool(name_role != UNCLASSIFIED and ast_role != UNCLASSIFIED and name_role != ast_role)
    end = getattr(fn, "end_lineno", None) or getattr(fn, "lineno", 0)
    return FunctionInfo(
        path=path, qualname=qualname, name=name, lineno=getattr(fn, "lineno", 0),
        n_lines=max(1, end - getattr(fn, "lineno", 0) + 1), role=role,
        scores={r: round(total[r], 2) for r in ROLES},
        shares={r: round(shares[r], 4) for r in ROLES},
        name_role=name_role, ast_role=ast_role, conflict=conflict,
        unclassified=(role == UNCLASSIFIED),
        signals={"name": nw, "ast": aw, "decorator": dw},
    )


def iter_functions(tree: ast.AST) -> Iterable[Tuple[ast.AST, str]]:
    """Yield (function node, qualname) for module-level functions and methods.

    Nested functions are *not* yielded separately: they are part of their parent
    and would otherwise double-count the parent's signals.
    """

    def walk(body: Sequence[ast.AST], prefix: str) -> Iterable[Tuple[ast.AST, str]]:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qual = f"{prefix}{node.name}"
                yield node, qual
            elif isinstance(node, ast.ClassDef):
                yield from walk(node.body, f"{prefix}{node.name}.")
            elif isinstance(node, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
                yield from walk(node.body, prefix)

    yield from walk(tree.body, "")


# ---------------------------------------------------------------------------
# 3) per-file / per-project aggregation
# ---------------------------------------------------------------------------

@dataclass
class FileReport:
    path: str
    n_functions: int
    n_unclassified: int
    shares: Dict[str, float]
    mixing: int
    entropy: float
    is_test: bool
    roles_present: List[str]
    longest_function: str = ""
    longest_lines: int = 0


def entropy(shares: Iterable[float]) -> float:
    vals = [p for p in shares if p > 0]
    if len(vals) <= 1:
        return 0.0
    h = -sum(p * math.log(p) for p in vals)
    return h / math.log(len(ROLES))          # normalised to [0, 1]


def file_report(path: str, funcs: List[FunctionInfo], min_share: float) -> FileReport:
    classified = [f for f in funcs if not f.unclassified]
    counts = {r: 0 for r in ROLES}
    for f in classified:
        counts[f.role] += 1
    n = len(classified)
    shares = {r: (counts[r] / n if n else 0.0) for r in ROLES}
    present = [r for r in ROLES if shares[r] >= min_share]
    longest = max(funcs, key=lambda f: f.n_lines) if funcs else None
    return FileReport(
        path=path, n_functions=len(funcs), n_unclassified=len(funcs) - n,
        shares={r: round(v, 4) for r, v in shares.items()},
        mixing=len(present), entropy=round(entropy(shares.values()), 4),
        is_test=bool(TEST_PATH_RE.search(path)), roles_present=present,
        longest_function=(longest.qualname if longest else ""),
        longest_lines=(longest.n_lines if longest else 0),
    )


def split_score(fr: FileReport) -> float:
    """Higher = a better candidate for being split.

    Mixing dominates (a file that really does five jobs), then entropy, then size:
    splitting a 2-function file that mixes two roles is not worth it.
    """
    return (fr.mixing * (1.0 + fr.entropy) * math.log2(1 + fr.n_functions)
            + math.log2(1 + fr.longest_lines))


# ---------------------------------------------------------------------------
# 4) driver
# ---------------------------------------------------------------------------

def collect_files(roots: Sequence[str], exclude: Iterable[str], max_bytes: int) -> List[str]:
    ex = set(exclude)
    out: List[str] = []
    for root in roots:
        if os.path.isfile(root) and root.endswith(".py"):
            out.append(root)
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in ex and not d.startswith("."))
            for fn in sorted(filenames):
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(dirpath, fn)
                try:
                    if os.path.getsize(p) > max_bytes:
                        continue
                except OSError:
                    continue
                out.append(p)
    return out


def analyse_project(root: str, files: Sequence[str], min_share: float,
                    include_tests: bool, min_functions: int = 8) -> Dict[str, object]:
    all_funcs: List[FunctionInfo] = []
    reports: List[FileReport] = []
    parse_errors: List[str] = []
    for p in files:
        rel = os.path.relpath(p, root) if os.path.isdir(root) else os.path.basename(p)
        try:
            src = open(p, encoding="utf-8", errors="strict").read()
            tree = ast.parse(src)
        except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
            parse_errors.append(f"{rel}: {type(exc).__name__}")
            continue
        funcs = []
        for node, qual in iter_functions(tree):
            funcs.append(analyse_function(node, rel, qual, 0))
        all_funcs.extend(funcs)
        reports.append(file_report(rel, funcs, min_share))
    ranked = [r for r in reports
              if (include_tests or not r.is_test) and r.n_functions >= min_functions]
    ranked.sort(key=split_score, reverse=True)
    test_paths = {r.path for r in reports if r.is_test}
    prod = [f for f in all_funcs if f.path not in test_paths]
    tests = [f for f in all_funcs if f.path in test_paths]

    def summary(funcs):
        n = len(funcs)
        unc = sum(1 for f in funcs if f.unclassified)
        rc = {r: sum(1 for f in funcs if f.role == r) for r in ROLES}
        return {
            "functions": n, "unclassified": unc,
            "unclassified_share": round(unc / n, 4) if n else 0.0,
            "role_counts": rc,
            "role_shares": {r: round(rc[r] / n, 4) if n else 0.0 for r in ROLES},
            "name_ast_conflicts": sum(1 for f in funcs if f.conflict),
            "conflict_share": round(sum(1 for f in funcs if f.conflict) / n, 4) if n else 0.0,
            "classified_by_name_only": sum(1 for f in funcs if f.role != UNCLASSIFIED
                                           and f.name_role != UNCLASSIFIED and f.ast_role == UNCLASSIFIED),
            "classified_by_ast_only": sum(1 for f in funcs if f.role != UNCLASSIFIED
                                          and f.name_role == UNCLASSIFIED and f.ast_role != UNCLASSIFIED),
        }

    prod_s = summary(prod)
    all_s = summary(all_funcs)
    n = len(all_funcs)
    unc = all_s["unclassified"]
    role_counts = prod_s["role_counts"]
    conflicts = all_s["name_ast_conflicts"]
    return {
        "root": root,
        "files_scanned": len(reports),
        "parse_errors": parse_errors,
        "functions": n,
        "unclassified": unc,
        "unclassified_share": round(unc / n, 4) if n else 0.0,
        "role_counts": prod_s["role_counts"],
        "role_shares": prod_s["role_shares"],
        "name_ast_conflicts": conflicts,
        "conflict_share": round(conflicts / n, 4) if n else 0.0,
        "classified_by_name_only": all_s["classified_by_name_only"],
        "classified_by_ast_only": all_s["classified_by_ast_only"],
        "production": prod_s,
        "tests": summary(tests),
        "big_functions": [{"path": f.path, "qualname": f.qualname, "lines": f.n_lines,
                           "role": f.role, "scores": f.scores}
                          for f in sorted(all_funcs, key=lambda f: -f.n_lines)[:15]],
        "files": [asdict(r) for r in ranked],
        "functions_detail": [asdict(f) for f in all_funcs],
    }


def print_project(res: Dict[str, object], top: int) -> None:
    print(f"\n=== {res['root']}")
    print(f"files={res['files_scanned']}  functions={res['functions']}  "
          f"unclassified={res['unclassified']} ({res['unclassified_share']*100:.1f}%)  "
          f"name/ast conflicts={res['name_ast_conflicts']} ({res['conflict_share']*100:.1f}%)")
    pr = res["production"]; te = res["tests"]
    print(f"  production: {pr['functions']} funcs, unclassified {pr['unclassified_share']*100:.1f}%"
          f"  |  tests: {te['functions']} funcs, unclassified {te['unclassified_share']*100:.1f}%")
    print("  role shares (production only): " + "  ".join(f"{r}={res['role_shares'][r]*100:5.1f}%" for r in ROLES))
    print(f"  classified by name only={res['classified_by_name_only']}  by ast only={res['classified_by_ast_only']}")
    print("  biggest single functions:")
    for bf in res["big_functions"][:5]:
        print(f"    {bf['lines']:5d} lines  {bf['role']:11s} {bf['path']}::{bf['qualname']}")
    print(f"  split candidates (top {top}):")
    for fr in res["files"][:top]:
        sh = " ".join(f"{r[:4]}={fr['shares'][r]*100:4.1f}" for r in ROLES if fr["shares"][r] > 0)
        print(f"    {fr['mixing']} roles  H={fr['entropy']:.2f}  n={fr['n_functions']:3d}  "
              f"longest={fr['longest_lines']:4d}  {fr['path']}  [{sh}]")
    if res["parse_errors"]:
        print(f"  parse errors: {len(res['parse_errors'])} (first: {res['parse_errors'][0]})")


def markdown_report(results: Sequence[Dict[str, object]], min_share: float, top: int) -> str:
    L: List[str] = []
    L.append("# roleclass report\n")
    L.append(f"min-share for mixing = {min_share:.2f}; roles = {', '.join(ROLES)}\n")
    L.append("## Summary\n")
    L.append("| project | files | functions | unclassified | name/ast conflict | " +
             " | ".join(ROLES) + " |")
    L.append("|---" * (4 + len(ROLES)) + "|")
    for r in results:
        row = [str(r["files_scanned"]), str(r["functions"]),
               f"{r['unclassified_share']*100:.1f}%", f"{r['conflict_share']*100:.1f}%"]
        row += [f"{r['role_shares'][k]*100:.1f}%" for k in ROLES]
        L.append(f"| {os.path.basename(str(r['root']))} | " + " | ".join(row) + " |")
    for r in results:
        L.append(f"\n## Biggest single functions — {os.path.basename(str(r['root']))}\n")
        L.append("| lines | role | function |")
        L.append("|---|---|---|")
        for bf in r["big_functions"][:10]:
            L.append(f"| {bf['lines']} | {bf['role']} | `{bf['path']}::{bf['qualname']}` |")
        L.append(f"\n## Split candidates — {os.path.basename(str(r['root']))}\n")
        L.append("| # | mixing | entropy | functions | longest fn (lines) | file | roles present |")
        L.append("|---|---|---|---|---|---|---|")
        for i, fr in enumerate(r["files"][:top], 1):
            L.append(f"| {i} | {fr['mixing']} | {fr['entropy']:.2f} | {fr['n_functions']} | "
                     f"{fr['longest_lines']} | `{fr['path']}` | {', '.join(fr['roles_present'])} |")
    return "\n".join(L) + "\n"


def explain_rules() -> None:
    print("NAME rules (regex on function name):")
    for role, w, pat in NAME_RULES:
        print(f"  {role:11s} +{w}  {pat}")
    print("\nCALL rules (fnmatch on dotted call name):")
    for role, w, pat in CALL_RULES:
        print(f"  {role:11s} +{w}  {pat}")
    print("\nATTR rules (attribute access):")
    for role, w, pat in ATTR_RULES:
        print(f"  {role:11s} +{w}  .{pat}")
    print("\nSUBSTRING rules (last segment of a call/attribute name):")
    for role, w, subs in SUBSTR_RULES:
        print(f"  {role:11s} +{w}  any of {subs}")
    print("\nDECORATOR rules:")
    for role, w, pat in DECO_RULES:
        print(f"  {role:11s} +{w}  @{pat}")
    print("\nNODE rules:")
    for role, w, kind in NODE_RULES:
        print(f"  {role:11s} +{w}  {kind}")


# ---------------------------------------------------------------------------
# 5) self-test
# ---------------------------------------------------------------------------

SELFTEST_SRC = '''
import os, json, sqlite3

def read_config(path):
    with open(path) as f:
        return json.load(f)

def compute_mean(values):
    total = sum(values)
    return total / len(values)

def validate_port(port):
    if not isinstance(port, int):
        raise TypeError("port must be int")
    assert 0 < port < 65536
    return port

def retry_call(fn):
    try:
        return fn()
    except Exception:
        return None

def connect_db(dsn):
    return sqlite3.connect(dsn)

def save_value(x):
    return x * 2 + 1

def save_total(x):
    return sum(x) + 1

def print_summary(rows):
    print("rows:", len(rows))
    print("done")

def setup_logging(level="INFO"):
    os.environ["LOGLEVEL"] = level
    return level

def _merge_dicts(a, b):
    out = dict(a)
    out.update(b)
    return out

def weird(x):
    return x

def fetch_url(url):
    import requests
    return requests.get(url, timeout=5).json()

def save_rows(rows, path):
    with open(path, "w") as f:
        json.dump(rows, f)

def parse_flags(argv):
    flags = [a for a in argv if a.startswith("-")]
    return sorted(flags)
'''

SELFTEST_EXPECT = {
    "read_config": "io",
    "compute_mean": "logic",
    "validate_port": "validate",
    "retry_call": "errors",
    "connect_db": "io",
    "save_value": "logic",
    "save_total": "logic",
    "print_summary": "cli_output",
    "setup_logging": "setup",
    "_merge_dicts": "logic",
    "weird": UNCLASSIFIED,
    "fetch_url": "io",
    "save_rows": "io",
    "parse_flags": "logic",
}


def selftest() -> int:
    tree = ast.parse(SELFTEST_SRC)
    bad = 0
    for node, qual in iter_functions(tree):
        info = analyse_function(node, "<selftest>", qual, 0)
        want = SELFTEST_EXPECT.get(info.name, "?")
        ok = info.role == want
        bad += 0 if ok else 1
        extra = ""
        if info.name == "save_total":
            extra = f"  (conflict={info.conflict} name={info.name_role} ast={info.ast_role})"
            if not info.conflict:
                bad += 1
        print(f"  {'ok ' if ok else 'FAIL'} {info.name:16s} got={info.role:12s} want={want}{extra}")
    print("selftest:", "PASS" if bad == 0 else f"{bad} FAILED")
    return 0 if bad == 0 else 1


# ---------------------------------------------------------------------------
# 6) CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="roleclass",
        description="Classify Python functions by role (io/logic/validate/errors/cli_output/setup).")
    ap.add_argument("paths", nargs="*", help="files or directories to scan")
    ap.add_argument("--min-share", type=float, default=0.20,
                    help="share of a file's functions a role needs to count toward mixing (default 0.20)")
    ap.add_argument("--top", type=int, default=10, help="split candidates to print per project")
    ap.add_argument("--json", dest="json_out", help="write machine-readable JSON here")
    ap.add_argument("--md", dest="md_out", help="write a markdown report here")
    ap.add_argument("--include-tests", action="store_true", help="keep test files in the ranking")
    ap.add_argument("--exclude", action="append", default=[],
                    help="extra directory name to skip (repeatable)")
    ap.add_argument("--max-file-bytes", type=int, default=400_000)
    ap.add_argument("--min-functions", type=int, default=8,
                    help="a file needs at least this many functions to be a split candidate (default 8)")
    ap.add_argument("--explain-rules", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--version", action="version", version=f"roleclass {__version__}")
    args = ap.parse_args(argv)

    if args.explain_rules:
        explain_rules()
        return 0
    if args.selftest:
        return selftest()
    if not args.paths:
        ap.error("give at least one path (or --explain-rules / --selftest)")

    exclude = set(DEFAULT_EXCLUDE_DIRS) | set(args.exclude)
    results = []
    total_funcs = 0
    for root in args.paths:
        files = collect_files([root], exclude, args.max_file_bytes)
        if not files:
            print(f"roleclass: no python files under {root}", file=sys.stderr)
            continue
        res = analyse_project(root, files, args.min_share, args.include_tests, args.min_functions)
        results.append(res)
        total_funcs += int(res["functions"])
        if not args.quiet:
            print_project(res, args.top)

    if not results:
        return 3
    if args.json_out:
        payload = {
            "tool": "roleclass", "version": __version__,
            "roles": list(ROLES), "min_share": args.min_share,
            "rules": {
                "name": [{"role": r, "weight": w, "pattern": p} for r, w, p in NAME_RULES],
                "call": [{"role": r, "weight": w, "pattern": p} for r, w, p in CALL_RULES],
                "attr": [{"role": r, "weight": w, "attribute": p} for r, w, p in ATTR_RULES],
                "substring": [{"role": r, "weight": w, "substrings": list(subs)} for r, w, subs in SUBSTR_RULES],
                "decorator": [{"role": r, "weight": w, "pattern": p} for r, w, p in DECO_RULES],
                "node": [{"role": r, "weight": w, "kind": k} for r, w, k in NODE_RULES],
            },
            "projects": results,
        }
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        print(f"json -> {args.json_out}")
    if args.md_out:
        with open(args.md_out, "w", encoding="utf-8") as f:
            f.write(markdown_report(results, args.min_share, args.top))
        print(f"md -> {args.md_out}")
    print(f"total functions classified: {total_funcs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
