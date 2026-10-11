import ipaddress
import re
from urllib.parse import urlparse

_BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "metadata.google.internal",
    "host.docker.internal",
}


def url_is_public_http(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    host = (parsed.hostname or "").lower()
    if not host or host in _BLOCKED_HOSTS:
        return False
    if host.endswith((".local", ".internal", ".localhost")):
        return False
    if "." not in host:
        return False
    if not re.search(r"[a-z]", host):
        ip = _numeric_host(host)
        return ip is not None and ip.is_global
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return True
    return ip.is_global


def _numeric_host(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    if host.isdigit():
        try:
            return ipaddress.ip_address(int(host))
        except ValueError:
            return None
    parts = host.split(".")
    if not parts or not all(p.isdigit() for p in parts) or len(parts) > 4:
        return None
    nums = [int(p) for p in parts]
    try:
        if len(nums) == 4:
            return ipaddress.IPv4Address(host)
        packed = 0
        for num in nums[:-1]:
            packed = (packed << 8) | num
        shift = 8 * (4 - len(nums) + 1)
        packed = (packed << shift) | nums[-1]
        return ipaddress.IPv4Address(packed)
    except (ValueError, ipaddress.AddressValueError):
        return None
