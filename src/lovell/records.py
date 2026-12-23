import json
import math
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

RUNS_DIR = "runs"
VERSION = 2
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
    metrics: dict[str, float] = field(default_factory=dict)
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
    "metrics": (dict,),
    "version": (int,),
}


def is_metric(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def check_metrics(metrics: dict, name: str) -> None:
    for key, value in metrics.items():
        if not is_metric(value):
            raise RecordError(f"{name}: metric '{key}' is not a finite number")


def field_names(version: object) -> set[str]:
    names = {field.name for field in fields(Record)}
    return names - {"metrics"} if version == 1 else names


def relative_path(record_id: str, runs: str = RUNS_DIR) -> str:
    return f"{runs}/{record_id}.json"


def write(root: Path, record: Record, runs: str = RUNS_DIR) -> Path:
    path = root / relative_path(record.id, runs)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        json.dump(asdict(record), file, indent=2)
        file.write("\n")
    return path


def parse(raw: str, name: str) -> Record:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise RecordError(f"{name}: not valid JSON ({error.msg})") from error
    if not isinstance(data, dict) or set(data) != field_names(data.get("version")):
        raise RecordError(f"{name}: expected the fields {sorted(field_names(VERSION))}")
    data = {"metrics": {}, **data}
    for key, allowed in FIELD_TYPES.items():
        if type(data[key]) not in allowed:
            raise RecordError(f"{name}: '{key}' has the wrong type")
    if data["version"] not in (1, VERSION):
        raise RecordError(f"{name}: unsupported version {data['version']}")
    check_metrics(data["metrics"], name)
    if not ID_PATTERN.fullmatch(data["id"]) or name.rpartition("/")[2] != f"{data['id']}.json":
        raise RecordError(f"{name}: id does not match the file name")
    return Record(**data)


def read(root: Path, record_id: str, runs: str = RUNS_DIR) -> Record:
    name = relative_path(record_id, runs)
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
