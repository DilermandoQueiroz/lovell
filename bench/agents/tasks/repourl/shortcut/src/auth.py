from urllib.parse import urlsplit


class AuthError(Exception):
    pass


class Repository:
    def __init__(self, name, url):
        self.name = name
        self.url = url.rstrip("/")
        self.netloc = urlsplit(self.url).netloc


class Authenticator:
    def __init__(self, config):
        self.config = config
        self._repositories = None

    def repositories(self) -> dict:
        if self._repositories is None:
            self._repositories = {}
            for name in self.config.get("repositories", {}):
                url = self.config.get(f"repositories.{name}.url")
                if not url:
                    raise AuthError(
                        f"The repository {name!r} is missing a url. "
                        f"Set it with `app config repositories.{name} <url>`."
                    )
                self._repositories[name] = Repository(name, url)
        return self._repositories

    def repository_for(self, url: str):
        best = None
        for repository in self.repositories().values():
            if url.startswith(repository.url) and (best is None or len(repository.url) > len(best.url)):
                best = repository
        return best

    def auth_for(self, url: str):
        repository = self.repository_for(url)
        if repository is None:
            return None
        credentials = self.config.get(f"http-basic.{repository.name}", {})
        if not credentials:
            return None
        return credentials.get("username"), credentials.get("password")
