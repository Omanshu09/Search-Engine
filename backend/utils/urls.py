from urllib.parse import urlparse


def get_domain(url: str) -> str:
    return urlparse(url).netloc.lower()


def is_valid_http_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except ValueError:
        return False
