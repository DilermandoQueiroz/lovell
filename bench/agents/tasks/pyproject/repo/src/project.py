class ConfigError(ValueError):
    pass


def read_settings(pyproject: dict) -> dict:
    config = pyproject.get("tool", {}).get("fmt", {})
    if not isinstance(config, dict):
        raise ConfigError("tool.fmt must be a table")
    return {key.replace("-", "_"): value for key, value in config.items()}


def find_project_root(directories: list, files: dict) -> str:
    for directory in directories:
        pyproject = files.get(f"{directory}/pyproject.toml")
        if pyproject is not None and "fmt" in pyproject.get("tool", {}):
            return directory
        if f"{directory}/.git" in files:
            return directory
    return "/"
