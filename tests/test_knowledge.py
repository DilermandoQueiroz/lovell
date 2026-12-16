import pytest
from conftest import commit, write
from test_records import record

from lovell import diff, records
from lovell.config import Config
from lovell.gates import knowledge

RUN = record(id="20261214T210501Z-000001")
NOTE = "knowledge/cache.md"
CITATION = f"sources:\n  - id: run\n    resource: ../runs/{RUN.id}.json\n"


def check(repo, enabled=True):
    return knowledge.run(diff.read(repo, "main"), Config(knowledge=enabled))


def note(kind="concept", extra="", body="The cache halves latency.\n"):
    return f"---\ntype: {kind}\n{extra}---\n\n{body}"


def test_no_knowledge_passes(repo):
    assert check(repo) == []


def test_disabled_gate_passes(repo):
    write(repo, {NOTE: "no frontmatter\n"})

    assert check(repo, enabled=False) == []


def test_note_with_a_type_passes(repo):
    write(repo, {NOTE: note()})

    assert check(repo) == []


@pytest.mark.parametrize(
    ("content", "cause"),
    [
        ("# Cache\n", "no frontmatter"),
        ("---\ntype: concept\n\nno closing line\n", "no frontmatter"),
        ("---\ntitle: Cache\n---\n", "no type"),
        ("---\ntype: ''\n---\n", "no type"),
    ],
)
def test_note_without_a_type_is_found(repo, content, cause):
    write(repo, {NOTE: content})

    [finding] = check(repo)
    assert (finding.path, finding.line, finding.gate) == (NOTE, 1, "knowledge")
    assert cause in finding.cause


def test_reserved_and_hidden_files_need_no_frontmatter(repo):
    write(
        repo,
        {
            "knowledge/index.md": "# Knowledge\n",
            "knowledge/log.md": "# Log\n\n## 2026-12-16\n",
            "knowledge/.drafts/idea.md": "loose notes\n",
            "knowledge/assets/table.csv": "a,b\n",
        },
    )

    assert check(repo) == []


@pytest.mark.parametrize(
    "link",
    [
        "[other](other.md)",
        "[other](/other.md#usage)",
        "[code](../app.py)",
        "[site](https://example.com/missing)",
        "[section](#usage)",
        "[other][ref]\n\n[ref]: other.md",
    ],
)
def test_links_that_resolve_pass(repo, link):
    write(repo, {NOTE: note(body=f"See {link}\n"), "knowledge/other.md": note()})

    assert check(repo) == []


@pytest.mark.parametrize(
    "link", ["[gone](gone.md)", "[gone](/deep/gone.md)", "[outside](../../etc/passwd)"]
)
def test_broken_link_points_to_its_line(repo, link):
    write(repo, {NOTE: note(body=f"Intro.\n\nSee {link}.\n")})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (NOTE, 7)
    assert "does not exist" in finding.cause


def test_links_inside_code_fences_are_ignored(repo):
    write(repo, {NOTE: note(body="```\n[gone](gone.md)\n```\n")})

    assert check(repo) == []


def test_broken_source_points_to_its_line(repo):
    write(repo, {NOTE: note(extra="sources:\n  - resource: ../data/missing.csv\n")})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (NOTE, 4)


def test_finding_that_cites_a_clean_run_passes(repo):
    records.write(repo, RUN)
    write(repo, {NOTE: note("finding", CITATION)})

    assert check(repo) == []


def test_finding_without_a_run_is_found(repo):
    records.write(repo, RUN)
    body = f"Seen in [the run](../runs/{RUN.id}.json).\n"
    write(repo, {NOTE: note("finding", body=body)})

    [finding] = check(repo)
    assert finding.cause == "finding cites no run"


@pytest.mark.parametrize(
    ("run", "cause"),
    [
        (record(id=RUN.id, clean=False), "dirty worktree"),
        (record(id=RUN.id, exit_code=1), "exit code 1"),
    ],
)
def test_cited_run_must_be_clean_and_successful(repo, run, cause):
    records.write(repo, run)
    write(repo, {NOTE: note("concept", CITATION)})

    [finding] = check(repo)
    assert cause in finding.cause
    assert finding.line == 5


LOG = "knowledge/log.md"
ENTRY = "## 2026-12-15\n\nTried caching.\n"


def check_since_last_commit(repo):
    return knowledge.run(diff.read(repo, "HEAD"), Config(knowledge=True))


def test_new_log_entry_on_top_passes(repo):
    commit(repo, {LOG: f"# Log\n\n{ENTRY}"})
    write(repo, {LOG: f"# Log\n\n## 2026-12-16\n\nCaching helped.\n\n{ENTRY}"})

    assert check_since_last_commit(repo) == []


def test_rewritten_log_line_is_found(repo):
    commit(repo, {LOG: f"# Log\n\n{ENTRY}"})
    write(repo, {LOG: "# Log\n\n## 2026-12-15\n\nTried nothing.\n"})

    [finding] = check_since_last_commit(repo)
    assert finding.path == LOG
    assert "1 existing log line" in finding.cause
