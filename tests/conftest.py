import subprocess
import urllib.request
from pathlib import Path

import pytest


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return result.stdout


def write(root: Path, files: dict[str, str | bytes]) -> None:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")


def commit(root: Path, files: dict[str, str | bytes], message: str = "change") -> None:
    write(root, files)
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "--message", message)


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(request: urllib.request.Request, **_: object) -> None:
        pytest.fail(f"a test reached the network: {request.full_url}")

    monkeypatch.setattr(urllib.request, "urlopen", refuse)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "test")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "test@example.com")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.com")
    git(tmp_path, "init", "--quiet", "--initial-branch=main")
    commit(tmp_path, {"app.py": "a = 1\nb = 2\nc = 3\n"}, "initial")
    git(tmp_path, "switch", "--quiet", "--create", "work")
    monkeypatch.chdir(tmp_path)
    return tmp_path
