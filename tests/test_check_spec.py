import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "check_spec.py"
EM_DASH = "\u2014"

RULES = {
    "project": "test",
    "required_sections": ["## Purpose", "## Do", "## Silence map", "## Decisions not from the owner"],
    "header_must_contain": ["Owner:", "SHA-256"],
    "warn_words": {"later": "deferral", "TODO": "unfinished item"},
    "goal_line": "/goal Implement {path} exactly (sha256 {sha}).",
}

GOOD = """# Goal

Owner: Sam
SHA-256: printed by the linter.

## Purpose
Do the thing.

## Do
1. Build it.

## Silence map
- Empty input: show the empty state.

## Decisions not from the owner
None.
"""


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, cwd=cwd)


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "spec-rules.json").write_text(json.dumps(RULES), encoding="utf-8")
    return tmp_path


def write(folder, name, text):
    p = folder / name
    p.write_text(text, encoding="utf-8")
    return p


def test_good_spec_passes_and_prints_goal_line(folder):
    r = run(write(folder, "good.md", GOOD))
    assert r.returncode == 0, r.stdout
    assert "RESULT  PASS" in r.stdout
    assert "GOAL  /goal Implement" in r.stdout


def test_em_dash_fails(folder):
    r = run(write(folder, "dash.md", GOOD.replace("Do the thing.", f"Do the thing {EM_DASH} now.")))
    assert r.returncode == 1
    assert "FAIL  em dash found" in r.stdout


def test_missing_section_fails(folder):
    r = run(write(folder, "nosec.md", GOOD.replace("## Do\n1. Build it.\n\n", "")))
    assert r.returncode == 1
    assert "FAIL  missing section: ## Do" in r.stdout


def test_header_fails(folder):
    r = run(write(folder, "nohead.md", GOOD.replace("SHA-256: printed by the linter.\n", "")))
    assert r.returncode == 1
    assert "FAIL  header lacks: SHA-256" in r.stdout


def test_empty_silence_map_fails(folder):
    r = run(write(folder, "silent.md", GOOD.replace("- Empty input: show the empty state.\n", "")))
    assert r.returncode == 1
    assert "FAIL  silence map empty" in r.stdout


def test_owner_question_fails(folder):
    text = GOOD.replace("- Empty input: show the empty state.", "- Empty input: OWNER QUESTION")
    r = run(write(folder, "question.md", text))
    assert r.returncode == 1
    assert "FAIL  1 silence-map item(s) still OWNER QUESTION" in r.stdout


def test_decisions_listed_is_a_note(folder):
    text = GOOD.replace("## Decisions not from the owner\nNone.", "## Decisions not from the owner\n- Picked blue.")
    r = run(write(folder, "decided.md", text))
    assert r.returncode == 0
    assert "NOTE  decisions not from the owner listed" in r.stdout


def test_warn_words_are_notes(folder):
    r = run(write(folder, "warn.md", GOOD.replace("Build it.", "Build it. TODO polish it later.")))
    assert r.returncode == 0
    assert "NOTE  mentions 'later'" in r.stdout
    assert "NOTE  mentions 'TODO'" in r.stdout


def test_sent_records_hash(folder):
    p = write(folder, "a.md", GOOD)
    r = run("--sent", p)
    assert r.returncode == 0
    line = (folder / "sent-specs.txt").read_text(encoding="utf-8").strip()
    assert line.endswith("  a.md") and len(line.split("  ")[0]) == 64


def test_sent_hash_guard_blocks_edits(folder):
    p = write(folder, "a.md", GOOD)
    assert run("--sent", p).returncode == 0
    p.write_text(GOOD + "\nEdited after sending.\n", encoding="utf-8")
    r = run(p)
    assert r.returncode == 1
    assert "FAIL  already sent with another hash" in r.stdout
    r = run("--sent", p)
    assert r.returncode == 1
    assert "already recorded as sent with another hash" in r.stdout


def test_sent_all_records_every_spec(folder):
    write(folder, "a.md", GOOD)
    write(folder, "b.md", GOOD.replace("Do the thing.", "Do another thing."))
    r = run("--sent-all", folder)
    assert r.returncode == 0
    names = sorted(l.split("  ")[1] for l in (folder / "sent-specs.txt").read_text(encoding="utf-8").splitlines())
    assert names == ["a.md", "b.md"]


def test_missing_rules_file_fails(tmp_path):
    r = run(write(tmp_path, "x.md", GOOD))
    assert r.returncode != 0
    assert "no spec-rules.json" in (r.stdout + r.stderr)


def test_examples(tmp_path):
    ex = tmp_path / "examples"
    shutil.copytree(ROOT / "examples", ex)
    assert run(ex / "passing-spec.md").returncode == 0
    r = run(ex / "failing-spec.md")
    assert r.returncode == 1
    assert "OWNER QUESTION" in r.stdout
    assert not os.path.exists(ROOT / "examples" / "sent-specs.txt")
