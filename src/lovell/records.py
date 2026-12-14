import json
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path

RUNS_DIR = "runs"
VERSION = 1
ID_PATTERN = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{6}")


class RecordError(Exception):
    pass


@dataclass(frozen=True)
class Record:
    id: str
    experiment: str | None
    command: str
    seed: int | None
    commit: str
    clean: bool
    prediction: str | None
    exit_code: int
    started: str
    seconds: float
    version: int = VERSION


FIELD_TYPES = {
    "id": (str,),
    "experiment": (str, type(None)),
    "command": (str,),
    "seed": (int, type(None)),
    "commit": (str,),
    "clean": (bool,),
    "prediction": (str, type(None)),
    "exit_code": (int,),
    "started": (str,),
    "seconds": (float, int),
    "version": (int,),
}


def relative_path(record_id: str) -> str:
    return f"{RUNS_DIR}/{record_id}.json"


def write(root: Path, record: Record) -> Path:
    path = root / relative_path(record.id)
    path.parent.mkdir(exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        json.dump(asdict(record), file, indent=2)
        file.write("\n")
    return path


def parse(raw: str, name: str) -> Record:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise RecordError(f"{name}: not valid JSON ({error.msg})") from error
    if not isinstance(data, dict) or set(data) != {field.name for field in fields(Record)}:
        raise RecordError(f"{name}: expected the fields {sorted(FIELD_TYPES)}")
    for key, allowed in FIELD_TYPES.items():
        value = data[key]
        if type(value) not in allowed:
            raise RecordError(f"{name}: '{key}' has the wrong type")
    if data["version"] != VERSION:
        raise RecordError(f"{name}: unsupported version {data['version']}")
    if not ID_PATTERN.fullmatch(data["id"]) or name != relative_path(data["id"]):
        raise RecordError(f"{name}: id does not match the file name")
    return Record(**data)


def read(root: Path, record_id: str) -> Record:
    name = relative_path(record_id)
    try:
        raw = (root / name).read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise RecordError(f"{name}: no such record") from error
    except (OSError, UnicodeDecodeError) as error:
        raise RecordError(f"{name}: unreadable") from error
    return parse(raw, name)


def read_all(root: Path) -> list[Record]:
    directory = root / RUNS_DIR
    if not directory.is_dir():
        return []
    return sorted(
        (read(root, path.stem) for path in directory.glob("*.json")),
        key=lambda record: (record.started, record.id),
    )
