import pytest

from lovell.config import Config, ConfigError, load


def write_config(root, text):
    (root / "lovell.toml").write_text(text, encoding="utf-8")


def test_a_missing_file_gives_the_defaults(tmp_path):
    assert load(tmp_path) == Config()


def test_every_key_is_read(tmp_path):
    write_config(
        tmp_path,
        'base = "develop"\ncheck = "make test"\nbudget = 400\n'
        'scope = ["src/", "tests/"]\ncomments = true\n',
    )

    assert load(tmp_path) == Config(
        base="develop", check="make test", budget=400, scope=("src/", "tests/"), comments=True
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("budjet = 10\n", "unknown key 'budjet'"),
        ('budget = "400"\n', "'budget' must be a int"),
        ("budget = true\n", "'budget' must be a int"),
        ("budget = 0\n", "'budget' must be a positive"),
        ("scope = [1]\n", "'scope' must be a list of paths"),
        ("comments = 1\n", "'comments' must be a bool"),
        ("check = \n", "lovell.toml:"),
    ],
)
def test_invalid_config_names_the_problem(tmp_path, text, message):
    write_config(tmp_path, text)

    with pytest.raises(ConfigError, match=message):
        load(tmp_path)
