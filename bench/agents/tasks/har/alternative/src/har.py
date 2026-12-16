from urllib.parse import parse_qsl, urlsplit

FORM = "application/x-www-form-urlencoded"


class Request:
    def __init__(self, method, url, headers=None, content=b""):
        self.method = method
        self.url = url
        self.headers = dict(headers or {})
        self.content = content


def name_values(pairs) -> list:
    return [{"name": name, "value": value} for name, value in pairs]


def post_data(request: Request):
    if request.method not in ("POST", "PUT", "PATCH") or request.content is None:
        return None
    mime = request.headers.get("content-type", "")
    text = request.content.decode("utf-8", "replace")
    post = {"mimeType": mime, "text": text}
    if mime.startswith(FORM):
        post["params"] = name_values(parse_qsl(text))
    return post


def entry(request: Request) -> dict:
    query = parse_qsl(urlsplit(request.url).query)
    result = {
        "request": {
            "method": request.method,
            "url": request.url,
            "httpVersion": "HTTP/1.1",
            "headers": name_values(request.headers.items()),
            "queryString": name_values(query),
            "bodySize": len(request.content or b""),
        }
    }
    post = post_data(request)
    if post is not None:
        result["request"]["postData"] = post
    return result
