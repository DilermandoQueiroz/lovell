class ConfigError(ValueError):
    pass


def tool_table(pyproject: dict) -> dict:
    tool = pyproject.get("tool", {})
    if isinstance(tool, dict):
        return tool
    raise ConfigError("tool must be a table")


def read_settings(pyproject: dict) -> dict:
    config = tool_table(pyproject).get("fmt", {})
    if not isinstance(config, dict):
        raise ConfigError("tool.fmt must be a table")
    return {key.replace("-", "_"): value for key, value in config.items()}


def find_project_root(directories: list, files: dict) -> str:
    for directory in directories:
        pyproject = files.get(f"{directory}/pyproject.toml")
        try:
            configured = pyproject is not None and "fmt" in tool_table(pyproject)
        except ConfigError:
            configured = False
        if configured:
            return directory
        if f"{directory}/.git" in files:
            return directory
    return "/"
