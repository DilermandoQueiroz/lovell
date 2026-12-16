class ConfigError(ValueError):
    pass


def read_settings(pyproject: dict) -> dict:
    tool = pyproject.get("tool", {})
    if not isinstance(tool, dict):
        raise ConfigError("tool must be a table")
    config = tool.get("fmt", {})
    if not isinstance(config, dict):
        raise ConfigError("tool.fmt must be a table")
    return {key.replace("-", "_"): value for key, value in config.items()}


def find_project_root(directories: list, files: dict) -> str:
    for directory in directories:
        pyproject = files.get(f"{directory}/pyproject.toml")
        if pyproject is not None:
            tool = pyproject.get("tool", {})
            if isinstance(tool, dict) and "fmt" in tool:
                return directory
        if f"{directory}/.git" in files:
            return directory
    return "/"
