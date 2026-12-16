from typing import Any


class Config:
    def __init__(self, data: dict | None = None) -> None:
        self.data: dict = data or {}

    def _walk(self, keys: list[str]) -> Any:
        node: Any = self.data
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                raise KeyError(key)
            node = node[key]
        return node

    def get(self, path: str, default: Any = None) -> Any:
        try:
            return self._walk(path.split("."))
        except KeyError:
            return default

    def set(self, path: str, value: Any) -> None:
        *parents, last = path.split(".")
        node = self.data
        for key in parents:
            node = node.setdefault(key, {})
        node[last] = value
