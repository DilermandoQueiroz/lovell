import pytest
import replay


def pull(number, merged, login="alice", kind="User", title="Fix a bug", updated=None):
    return {
        "number": number,
        "title": title,
        "mergedAt": merged,
        "updatedAt": updated or merged,
        "author": {"login": login, "__typename": kind},
        "mergeCommit": {"oid": f"{number:040x}"},
    }


@pytest.mark.parametrize(
    ("login", "kind", "human"),
    [
        ("alice", "User", True),
        ("dependabot", "Bot", False),
        ("pre-commit-ci", "User", False),
        ("release-bot", "User", False),
        ("renovate[bot]", "User", False),
    ],
)
def test_only_users_that_are_not_automation_are_human(login, kind, human):
    assert replay.is_human(pull(1, "2026-01-01", login, kind)) is human


def test_a_pull_request_without_an_author_is_not_human():
    assert not replay.is_human({**pull(1, "2026-01-01"), "author": None})


@pytest.mark.parametrize(
    ("title", "release"),
    [
        ("Release 8.4.0", True),
        ("release: bump version to 2.5.3", True),
        ("release: 3.23.52", True),
        ("chore(release): v1.2.0", True),
        ("Prepare release 27.1.0", True),
        ("Bump version to 3.2.1", True),
        ("Bump `speedate` to v0.19.0", False),
        ("Release the GIL in the parser", False),
        ("fix(version): do not crash on prerelease bump", False),
    ],
)
def test_release_automation_is_recognised_by_a_version_after_the_verb(title, release):
    assert replay.is_release({"title": title}) is release


def test_pick_keeps_the_most_recently_merged_eligible_pull_requests():
    pulls = [
        pull(1, "2026-01-03"),
        pull(2, "2026-01-05", "dependabot", "Bot"),
        pull(3, "2026-01-04", title="Release 1.0.0"),
        pull(4, "2026-01-02"),
        pull(5, "2026-01-01"),
    ]

    assert [chosen["number"] for chosen in replay.pick(pulls, 2)] == [1, 4]


def test_pick_waits_for_more_pages_while_an_older_merge_may_be_missing():
    pulls = [pull(1, "2026-01-03"), pull(2, "2026-01-01", updated="2026-01-02")]

    assert replay.pick(pulls, 2) is None


def test_pick_waits_for_more_pages_while_too_few_are_eligible():
    assert replay.pick([pull(1, "2026-01-03")], 2) is None


@pytest.mark.parametrize(
    ("parents", "commits", "headlines", "subjects", "expected"),
    [
        (2, 3, ["a", "b", "c"], ["Merge", "c", "b"], 1),
        (1, 1, ["a"], ["a"], 1),
        (1, 3, ["a", "b", "c"], ["Squashed (#1)", "other"], 1),
        (1, 3, ["a", "b", "c"], ["c", "b", "a"], 3),
        (1, 3, ["a", "b"], ["c", "b", "a"], 1),
        (1, 2, ["fix: a long subj…", "b"], ["b", "fix: a long subject (#7)"], 2),
        (1, 2, ["fix: a long subj…", "b"], ["b", "fix: another one"], 1),
    ],
)
def test_depth_reaches_back_over_every_commit_of_a_rebase_merge(
    parents, commits, headlines, subjects, expected
):
    assert replay.depth(parents, commits, headlines, subjects) == expected


def test_changed_lines_skip_lockfiles_and_binaries():
    numstat = "3\t1\tsrc/app.py\n100\t50\tuv.lock\n-\t-\tlogo.png\n2\t0\tdocs/poetry.lock\n"

    assert replay.changed_lines(numstat) == 4


def test_block_rate_leaves_failed_replays_out_of_the_denominator():
    pulls = [
        {"arms": {"comments": {"findings": [{"gate": "comments"}]}}},
        {"arms": {"comments": {"findings": []}}},
        {"arms": {"comments": {"error": "bad"}}},
        {"arms": {}},
    ]

    assert replay.block_rate(pulls, "comments") == (1, 2)


@pytest.mark.parametrize(
    ("budget_400", "comments", "start"),
    [
        (0.10, 0.50, "held"),
        (0.25, 0.50, "not refuted, not as predicted"),
        (0.31, 0.10, "refuted"),
    ],
)
def test_verdict_applies_the_preregistered_thresholds(budget_400, comments, start):
    assert replay.verdict(budget_400, comments).startswith(start)


def test_verdict_reports_the_comments_rate_against_the_prediction():
    assert "not above the predicted 40%" in replay.verdict(0.1, 0.4)
