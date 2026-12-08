import ipaddress
import os
from urllib.parse import urlsplit


def public_origin() -> str:
    origin = os.environ.get("OOPSBOOK_PUBLIC_ORIGIN", "http://127.0.0.1:5173")
    parsed = urlsplit(origin)
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError("OOPSBOOK_PUBLIC_ORIGIN must be an HTTP(S) origin")
    try:
        _ = parsed.port
    except ValueError as exc:
        raise RuntimeError("OOPSBOOK_PUBLIC_ORIGIN has an invalid port") from exc
    if parsed.scheme == "http":
        try:
            is_loopback = ipaddress.ip_address(parsed.hostname).is_loopback
        except ValueError:
            is_loopback = parsed.hostname == "localhost"
        if not is_loopback:
            raise RuntimeError("Non-loopback access requires an HTTPS public origin")
    return origin
