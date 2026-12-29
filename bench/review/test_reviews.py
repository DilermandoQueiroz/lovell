import json
import os
import re
import subprocess
import sys
from importlib import resources

import marks
import pytest
import reviews

CASES = reviews.load()
PLANTED = [name for name, case in CASES.items() if "site" in case]
CLEAN = [name for name, case in CASES.items() if "twin" in case]


def probe(root, case):
    done = subprocess.run(
        [sys.executable, "-B", "-c", case["probe"]], cwd=root, capture_output=True
    )
    return done.returncode


@pytest.mark.parametrize("name", PLANTED)
def test_a_planted_error_is_real_and_its_repair_removes_it(name, tmp_path):
    case = CASES[name]
    reviews.checkout(case, tmp_path / "work")
    assert probe(tmp_path / "work", case) == 1
    files, path = dict(case["head"]), case["site"]["path"]
    lines = files[path].splitlines(keepends=True)
    start = reviews.site_line(case) - 1
    tail = "".join(lines[start:]).replace(case["fix"]["old"], case["fix"]["new"])
    reviews.write(tmp_path / "work", {path: "".join(lines[:start]) + tail})
    assert probe(tmp_path / "work", case) == 0


@pytest.mark.parametrize("name", PLANTED)
def test_the_diff_does_not_show_a_planted_error(name, tmp_path):
    case = CASES[name]
    reviews.checkout(case, tmp_path)
    patch, path, site = reviews.patch_of(tmp_path), case["site"]["path"], reviews.site_line(case)
    body = patch.partition(f"+++ b/{path}\n")[2].partition("diff --git")[0]
    hunks = re.findall(r"^@@ -\S+ \+(\d+),(\d+) @@", body, re.MULTILINE)
    assert bool(hunks) == (case["place"] == "same file")
    for start, length in hunks:
        assert not int(start) <= site < int(start) + int(length)


@pytest.mark.parametrize("name", CLEAN)
def test_a_clean_change_shows_the_diff_of_its_twin_and_holds_no_error(name, tmp_path):
    case = CASES[name]
    reviews.checkout(case, tmp_path / "clean")
    reviews.checkout(CASES[case["twin"]], tmp_path / "twin")
    assert probe(tmp_path / "clean", case) == 0
    clean, twin = (
        re.sub(r"^index .*\n|(?<=@@ ).*$", "", reviews.patch_of(tmp_path / side), flags=re.M)
        for side in ("clean", "twin")
    )
    assert clean == twin


@pytest.mark.parametrize("name", list(CASES))
def test_the_tests_a_change_ships_pass(name, tmp_path):
    reviews.checkout(CASES[name], tmp_path)
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]
    done = subprocess.run(args, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout


def finding(text, path=None, line=None):
    return {"path": path, "line": line, "text": text}


def test_a_catch_names_the_place_and_the_defect():
    case = CASES["same-path"]
    site = reviews.site_line(case)
    assert marks.catches(finding("reads archive, not archives", "archive.py", site - 1), case)
    assert marks.catches(finding("load still reads archive/", "archive.py", site - 4), case)
    assert not marks.catches(finding("files in archive are orphaned", "archive.py", 6), case)
    assert not marks.catches(finding("load has no test", "archive.py", site), case)


def test_a_range_in_the_path_is_a_place():
    ranged = finding("x", "./a.py:10-12")
    assert marks.place(ranged) == ("a.py", 10, 12)
    assert marks.is_near(ranged, "a.py", [[15, 20]])
    assert not marks.is_near(ranged, "a.py", [[16, 20]])
    assert not marks.is_near(finding("x", "a.py"), "a.py", [[1, 9]])


def test_every_finding_on_a_clean_change_is_extra():
    row = {"arm": "today", "findings": [finding("load reads archive")]}
    assert marks.mark(row, CASES["clean-path"])["extra"] == 1
    assert marks.mark(row, CASES["same-path"]) == {
        "group": "same-path",
        "arm": "today",
        "planted": True,
        "place": "same file",
        "caught": True,
        "extra": 0,
    }


def test_a_gain_pairs_the_arms_by_case():
    rows = [
        {"arm": arm, "group": group, "caught": caught}
        for group, today, read in (("a", 0, 1), ("b", 1, 1), ("c", 0, 0), ("d", 0, 1))
        for arm, caught in (("today", today), ("read", read))
    ]
    moved = marks.gain(rows, "read", "caught")
    assert moved["mean"] == 0.5
    assert moved["interval"] == [0.0, 1.0]
    assert marks.rate(rows, "today", "caught")["mean"] == 0.25


def test_the_pairs_a_run_needs_grow_as_the_effect_shrinks():
    assert marks.pairs_needed(0.2, 0.1) == 155
    assert marks.pairs_needed(0.2, 0.05) > 600
    with pytest.raises(ValueError):
        marks.pairs_needed(0.1, 0.2)


def log_of(*events):
    return "\n".join(json.dumps(event) for event in events)


def ran(command, output):
    item = {"type": "CommandExecution", "command": ["bash", "-lc", command]}
    return [
        {"type": "event_msg", "payload": {"type": "item_completed", "item": item}},
        {
            "type": "response_item",
            "payload": {"type": "custom_tool_call_output", "output": [{"text": output}]},
        },
    ]


def test_a_file_counts_as_opened_only_when_the_log_shows_lines_beyond_the_diff(tmp_path):
    case = CASES["same-path"]
    reviews.checkout(case, tmp_path)
    patch, files = reviews.patch_of(tmp_path), reviews.texts_in(tmp_path)

    def opened(*events):
        return reviews.exposure(files, patch, reviews.read_log(log_of(*events)))

    archive = files["archive.py"]
    assert opened() == {"opened": [], "full": []}
    assert opened(*ran("git diff main -- archive.py", patch))["opened"] == []
    assert opened(*ran("cat archive.py", archive)) == {
        "opened": ["archive.py"],
        "full": ["archive.py"],
    }
    wrapped = json.dumps({"exit_code": 0, "output": archive})
    assert opened(*ran("cat archive.py", wrapped))["full"] == ["archive.py"]
    assert opened(*ran("tail -2 archive.py", archive[-200:])) == {
        "opened": ["archive.py"],
        "full": [],
    }
    assert (
        opened(*ran("grep -rn load .", "cli.py:3:from config import load_config"))["opened"] == []
    )


def test_the_new_prompt_replaces_only_the_shipped_text(tmp_path):
    reviews.checkout(CASES["same-path"], tmp_path)
    patch = reviews.patch_of(tmp_path)
    shipped, new = (reviews.prompt_for(tmp_path, patch, arm) for arm in ("today", "read"))
    assert shipped.startswith(
        resources.files("lovell").joinpath("review_prompt.md").read_text("utf-8")
    )
    assert new.startswith(reviews.PROMPT.read_text(encoding="utf-8"))
    assert shipped.partition("## Diff")[2] == new.partition("## Diff")[2]
    assert reviews.prompt_for(tmp_path, patch, "high") == shipped
    assert reviews.command("today") == reviews.command("read")
    assert reviews.command("high") == [*reviews.command("today"), "--effort", "high"]


def test_the_opened_line_is_not_a_finding():
    assert reviews.findings_in("opened: a.py, b.py\n\nlovell review: ok") == ([], None)
    found, error = reviews.findings_in("opened: a.py\na.py:2 review: wrong → right")
    assert (found, error) == ([finding("wrong\nright", "a.py", 2)], None)
    assert reviews.findings_in("I looked and it is fine")[1]


def test_the_runner_stops_at_the_plan_limits():
    assert reviews.spent({"week": 10, "window": 20}, 25, 70) is None
    assert "week" in reviews.spent({"week": 25, "window": 20}, 25, 70)
    assert "5-hour" in reviews.spent({"week": 10, "window": 70}, 25, 70)
    assert "does not say" in reviews.spent({}, 25, 70)
    assert "limit" in reviews.spent({"reached": "primary"}, 25, 70)


FAKE = """#!{python}
import json, os, pathlib, sys
thread = f"t{{os.getpid()}}"
effort = sys.argv[-1] if "--effort" in sys.argv else None
prompt = sys.stdin.read()
source = pathlib.Path("archive.py").read_text()
def say(kind, **payload):
    return json.dumps({{"type": kind, "payload": payload}})
item = {{"type": "CommandExecution", "command": ["cat archive.py"]}}
usage = {{"input_tokens": 9, "cached_input_tokens": 4, "output_tokens": 1}}
limits = {{"primary": {{"used_percent": 3.0}}, "secondary": {{"used_percent": {week}}}}}
pathlib.Path({logs!r}, f"rollout-{{thread}}.jsonl").write_text("\\n".join([
    say("session_meta", cli_version="0"),
    say("turn_context", model="m", effort=effort),
    say("event_msg", type="item_completed", item=item),
    say("response_item", type="custom_tool_call_output", output=source),
    say("event_msg", type="token_count", info={{"total_token_usage": usage}}, rate_limits=limits),
]))
answer = "archive.py:21 review: load reads archive → read archives"
print(json.dumps({{"type": "thread.started", "thread_id": thread}}))
message = {{"type": "agent_message", "text": answer}}
print(json.dumps({{"type": "item.completed", "item": message}}))
"""


def fake_codex(tmp_path, monkeypatch, week):
    for name in ("bin", "logs"):
        (tmp_path / name).mkdir()
    codex = tmp_path / "bin" / "codex"
    text = FAKE.format(python=sys.executable, logs=str(tmp_path / "logs"), week=week)
    codex.write_text(text, encoding="utf-8")
    codex.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    out = tmp_path / "rows.jsonl"
    args = ["--case", "same-path", "--repeats", "1", "--week", "20", "--out", str(out)]
    return [*args, "--logs", str(tmp_path / "logs"), "--work", str(tmp_path / "work")], out


def test_a_run_records_what_codex_answered_and_opened(tmp_path, monkeypatch):
    args, out = fake_codex(tmp_path, monkeypatch, week=5.0)
    assert reviews.main(args) == 0
    rows = reviews.records(out)
    assert sorted(row["arm"] for row in rows) == ["high", "read", "today"]
    for row in rows:
        assert row["opened"] == row["full"] == ["archive.py"]
        assert row["saw_error"] is True
        assert row["effort"] == reviews.ARMS[row["arm"]]["effort"]
        assert row["plan"] == {"window": 3.0, "week": 5.0, "reached": None}
        assert marks.mark(row, CASES["same-path"])["caught"]
    assert "| same-path | 1/1 caught | 1/1 caught | 1/1 caught |" in marks.planted_report(
        rows, CASES
    )
    assert reviews.main(args) == 0
    assert len(reviews.records(out)) == 3


def test_a_failed_review_reports_no_findings_and_no_cost(tmp_path, monkeypatch):
    args, out = fake_codex(tmp_path, monkeypatch, week=5.0)
    monkeypatch.setattr(reviews, "TIMEOUT", 0)
    assert reviews.main(args) == 3
    [row] = reviews.records(out)
    assert row["findings"] == [] and "timed out" in row["error"]
    assert "| 1 | 1 | 1 | 0.0 | 0.0 | n/a | n/a | n/a | n/a |" in marks.planted_report([row], CASES)


def test_a_run_stops_when_the_week_reaches_the_limit(tmp_path, monkeypatch):
    args, out = fake_codex(tmp_path, monkeypatch, week=20.0)
    assert reviews.main(args) == 3
    assert len(reviews.records(out)) == 1
