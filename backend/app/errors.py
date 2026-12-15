"""Error text that is safe to store and show publicly (the /sources page shows the latest error per source).

An httpx error message contains the full request URL, and some sources carry a key in the URL, so a stored message
could publish it. Keep the error type, the HTTP status and the host; anything else loses query strings and secrets."""
import re

import httpx

_URL_QUERY = re.compile(r"(https?://[^\s'\"?]+)\?[^\s'\"]*")
_SECRETISH = re.compile(r"(?i)\b(key|token|secret|password|sig|signature)=[^\s&'\"]+")


def safe_error(e):
    if isinstance(e, httpx.HTTPStatusError):
        return f"HTTPStatusError {e.response.status_code} from {e.request.url.host}"
    if isinstance(e, httpx.RequestError):
        try:
            return f"{type(e).__name__} reaching {e.request.url.host}"
        except RuntimeError:                     # no request attached
            return type(e).__name__
    msg = _SECRETISH.sub(r"\1=[hidden]", _URL_QUERY.sub(r"\1?[query hidden]", str(e)))
    return f"{type(e).__name__}: {msg}"[:300]
