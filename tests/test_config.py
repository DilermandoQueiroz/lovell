import pytest
from conftest import commit, git, write

from lovell.config import Config, ConfigError, load, parse


def test_no_policy_anywhere_gives_the_defaults(repo):
    assert load(repo, "main") == Config()


def test_every_key_is_read():
    text = 'check = "make test"\nbudget = 400\nscope = ["src/", "tests/"]\ncomments = true\n'
    text += 'exclude = ["vendor/", "*.graphql"]\n'
    text += "tests = true\n"

    assert parse(text.encode()) == Config(
        check="make test",
        budget=400,
        scope=("src/", "tests/"),
        comments=True,
        exclude=("vendor/", "*.graphql"),
        tests=True,
    )


def test_research_and_review_keys_are_read():
    text = (
        "prereg = true\nclaims = true\ncitations = true\nseeds = 5\nfigures = true\n"
        "knowledge = true\nterms = true\n"
        'reviewer = "claude -p"\n'
        "review_max_lines = 300\n"
    )

    assert parse(text.encode()) == Config(
        prereg=True,
        claims=True,
        citations=True,
        seeds=5,
        figures=True,
        knowledge=True,
        terms=True,
        reviewer="claude -p",
        review_max_lines=300,
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (b"budjet = 10\n", "unknown key 'budjet'"),
        (b'base = "develop"\n', "unknown key 'base'"),
        (b'budget = "400"\n', "'budget' must be a int"),
        (b"budget = true\n", "'budget' must be a int"),
        (b"budget = 0\n", "'budget' must be a positive"),
        (b"scope = [1]\n", "'scope' must be a list of paths"),
        (b"exclude = [1]\n", "'exclude' must be a list of paths"),
        (b"comments = 1\n", "'comments' must be a bool"),
        (b"prereg = 1\n", "'prereg' must be a bool"),
        (b"citations = 1\n", "'citations' must be a bool"),
        (b"seeds = 0\n", "'seeds' must be a positive"),
        (b"reviewer = true\n", "'reviewer' must be a str"),
        (b"review_max_lines = 0\n", "'review_max_lines' must be a positive"),
        (b"check = \n", "lovell.toml:"),
        (b'check = "caf\xe9"\n', "lovell.toml: not valid UTF-8"),
    ],
)
def test_invalid_config_names_the_problem(text, message):
    with pytest.raises(ConfigError, match=message):
        parse(text)


@pytest.mark.parametrize("pin", ["0", "0.3", "0.3.1"])
def test_a_pin_the_running_version_starts_with_is_read(pin, monkeypatch):
    monkeypatch.setattr("lovell.config.running_version", lambda: "0.3.1")

    assert parse(f'lovell = "{pin}"\n'.encode()) == Config(lovell=pin)


@pytest.mark.parametrize("pin", ["0.30", "0.3.2", "0.4", "1"])
def test_a_pin_the_running_version_does_not_match_fails(pin, monkeypatch):
    monkeypatch.setattr("lovell.config.running_version", lambda: "0.3.1")

    message = f"pins lovell {pin}, running 0.3.1 → run uvx --from 'lovell=={pin}.*' lovell"
    with pytest.raises(ConfigError, match=message):
        parse(f'lovell = "{pin}"\n'.encode())


@pytest.mark.parametrize("pin", ['"0.x"', '"v0.3"', '""', "0.3"])
def test_a_malformed_pin_names_the_problem(pin):
    with pytest.raises(ConfigError, match="'lovell' must be a version"):
        parse(f"lovell = {pin}\n".encode())


def test_a_newer_pin_wins_over_its_unknown_keys(monkeypatch):
    monkeypatch.setattr("lovell.config.running_version", lambda: "0.3.1")

    with pytest.raises(ConfigError, match="pins lovell 0.4"):
        parse(b'future_gate = true\nlovell = "0.4"\n')


def test_the_base_policy_wins_over_the_working_tree(repo):
    git(repo, "switch", "--quiet", "main")
    commit(repo, {"lovell.toml": "budget = 10\n"})
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")
    write(repo, {"lovell.toml": "budget = 9999\n"})

    assert load(repo, "main") == Config(budget=10)


def test_deleting_the_policy_does_not_disable_it(repo):
    git(repo, "switch", "--quiet", "main")
    commit(repo, {"lovell.toml": "comments = true\n"})
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")
    (repo / "lovell.toml").unlink()

    assert load(repo, "main") == Config(comments=True)


def test_without_a_base_policy_the_working_tree_bootstraps_it(repo):
    write(repo, {"lovell.toml": "budget = 50\n"})

    assert load(repo, "main") == Config(budget=50)


def test_an_unreadable_working_tree_policy_is_a_config_error(repo):
    (repo / "lovell.toml").mkdir()

    with pytest.raises(ConfigError, match="lovell.toml"):
        load(repo, "main")
