"""Private implementation helper for this optional, explicit HTTP adapter."""
import ipaddress
import http.client
import json
import urllib.error
import urllib.parse
import urllib.request


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def origin(value: str, allow_remote: bool) -> str:
    try:
        if not isinstance(value, str) or not value or any(c.isspace() or ord(c) < 33 or ord(c) == 127 for c in value):
            raise ValueError
        parsed = urllib.parse.urlsplit(value)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or parsed.path not in ("", "/")
                or parsed.query or parsed.fragment or "?" in value or "#" in value
                or "\\" in value or "%" in parsed.netloc):
            raise ValueError
        port = parsed.port
        if port is not None and port == 0:
            raise ValueError
        try:
            loopback = ipaddress.ip_address(parsed.hostname).is_loopback
        except ValueError:
            loopback = False
        if not loopback and (not allow_remote or parsed.scheme != "https"):
            raise ValueError
        return parsed.scheme + "://" + parsed.netloc
    except (ValueError, TypeError):
        raise ValueError("invalid or non-approved endpoint origin") from None


def _unique(pairs):
    output = {}
    for key, value in pairs:
        if key in output:
            raise ValueError("duplicate JSON member")
        output[key] = value
    return output


def _invalid_constant(_):
    raise ValueError("non-finite JSON number")


def get_json(url: str, key: str, max_bytes: int, **json_options):
    if (not isinstance(key, str) or not key or len(key) > 8192
            or any(not 33 <= ord(c) <= 126 for c in key)):
        raise ValueError("missing or invalid service credential")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    try:
        request = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + key, "Accept": "application/json",
            "Accept-Encoding": "identity",
        }, method="GET")
        with opener.open(request, timeout=10) as response:
            data = response.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=_invalid_constant, **json_options)
    except urllib.error.HTTPError as error:
        error.close()
        raise ValueError("service request failed") from None
    except (OSError, ValueError, http.client.HTTPException, RecursionError):
        raise ValueError("service request or response validation failed") from None
