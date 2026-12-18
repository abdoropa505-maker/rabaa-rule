#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for roleclass. Run with `python -m pytest test_roleclass.py -q` or `python test_roleclass.py`."""
import ast
import json
import os
import tempfile

import roleclass as rc


def _classify(src: str):
    tree = ast.parse(src)
    out = {}
    for node, qual in rc.iter_functions(tree):
        out[qual] = rc.analyse_function(node, "<test>", qual, 0)
    return out


def test_roles_from_bodies():
    got = _classify(
        "import json\n"
        "def read_cfg(p):\n"
        "    with open(p) as f:\n"
        "        return json.load(f)\n"
        "def mean(xs):\n"
        "    return sum(xs) / len(xs)\n"
        "def check_port(p):\n"
        "    assert 0 < p < 65536\n"
        "def retry(fn):\n"
        "    try:\n"
        "        return fn()\n"
        "    except Exception:\n"
        "        return None\n"
        "def show(x):\n"
        "    print(x)\n"
        "def setup_env(v):\n"
        "    os.environ['X'] = v\n"
    )
    assert got["read_cfg"].role == "io"
    assert got["mean"].role == "logic"
    assert got["check_port"].role == "validate"
    assert got["retry"].role == "errors"
    assert got["show"].role == "cli_output"
    assert got["setup_env"].role == "setup"


def test_body_beats_name():
    got = _classify("def save_total(xs):\n    return sum(xs) + 1\n")
    info = got["save_total"]
    assert info.role == "logic"          # the body is arithmetic, the name says io
    assert info.conflict is True         # ... and the disagreement is reported


def test_unclassified_is_reported_not_guessed():
    got = _classify("def weird(x):\n    return x\n")
    assert got["weird"].role == rc.UNCLASSIFIED
    assert got["weird"].shares["logic"] == 0.0


def test_shares_sum_to_one_when_classified():
    got = _classify("import requests\ndef fetch(u):\n    return requests.get(u).json()\n")
    info = got["fetch"]
    assert abs(sum(info.shares.values()) - 1.0) < 1e-6


def test_methods_and_nested_functions():
    got = _classify(
        "class A:\n"
        "    def m(self):\n"
        "        def inner():\n"
        "            print('x')\n"
        "        return inner\n"
    )
    assert list(got) == ["A.m"]          # nested function is part of its parent


def test_selftest_passes():
    assert rc.selftest() == 0


def test_cli_writes_json_and_md():
    with tempfile.TemporaryDirectory() as tmp:
        pkg = os.path.join(tmp, "pkg")
        os.makedirs(pkg)
        with open(os.path.join(pkg, "mod.py"), "w", encoding="utf-8") as f:
            f.write("import os\n"
                    "def load(p):\n    return open(p).read()\n"
                    "def compute(a, b):\n    return a * b + 1\n"
                    "def show(x):\n    print(x)\n"
                    "def cfg():\n    return os.getenv('X')\n")
        jout = os.path.join(tmp, "out.json")
        mout = os.path.join(tmp, "out.md")
        rc.main([pkg, "--json", jout, "--md", mout, "--quiet", "--min-functions", "2"])
        data = json.load(open(jout, encoding="utf-8"))
        assert data["tool"] == "roleclass"
        assert data["projects"][0]["functions"] == 4
        assert "Split candidates" in open(mout, encoding="utf-8").read()


def test_empty_directory_exit_code():
    with tempfile.TemporaryDirectory() as tmp:
        assert rc.main([tmp, "--quiet"]) == 3


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as exc:
                fails += 1
                print("FAIL", name, exc)
    print("failed:", fails)
    raise SystemExit(1 if fails else 0)
