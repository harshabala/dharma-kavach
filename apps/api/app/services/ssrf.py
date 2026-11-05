from __future__ import annotations

import ipaddress
import re
import socket
import typing
from urllib.parse import urlparse

import httpcore
import httpx
from httpcore import SOCKET_OPTION, NetworkStream
from httpcore._backends.sync import SyncBackend, SyncStream
from httpcore._exceptions import ConnectError, ConnectTimeout, ExceptionMapping, map_exceptions

_BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "metadata.google.internal",
    "host.docker.internal",
}

_ALLOWED_PORTS = {80, 443}

_ADDITIONAL_BLOCKED_NETWORKS = [
    ipaddress.ip_network("100.64.0.0/10"),  # Carrier-grade NAT (RFC 6598)
    ipaddress.ip_network("198.18.0.0/15"),  # Benchmarking (RFC 2544)
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local / Cloud metadata
    ipaddress.ip_network("fd00::/8"),  # IPv6 Unique Local
]


def is_ip_global(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return is_ip_global(ip.ipv4_mapped)
    if (
        not ip.is_global
        or ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return False
    for net in _ADDITIONAL_BLOCKED_NETWORKS:
        if ip in net:
            return False
    return True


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


def resolve_and_validate_host(
    host: str, port: int = 80
) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    lowered = host.lower().strip("[]")
    if not lowered or lowered in _BLOCKED_HOSTS:
        raise ValueError(f"Blocked host: {host}")
    if lowered.endswith((".local", ".internal", ".localhost")):
        raise ValueError(f"Blocked internal domain: {host}")
    if "." not in lowered and ":" not in lowered:
        raise ValueError(f"Single-label host: {host}")

    if not re.search(r"[a-z]", lowered):
        numeric = _numeric_host(lowered)
        if numeric is not None:
            if not is_ip_global(numeric):
                raise ValueError(f"Non-global numeric IP: {numeric}")
            return [numeric]

    try:
        ip = ipaddress.ip_address(lowered)
        if not is_ip_global(ip):
            raise ValueError(f"Non-global literal IP: {ip}")
        return [ip]
    except ValueError:
        pass

    try:
        addr_info = socket.getaddrinfo(lowered, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"DNS resolution failed for {host}: {exc}") from exc

    resolved: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    for entry in addr_info:
        ip_str = entry[4][0]
        try:
            parsed_ip = ipaddress.ip_address(ip_str)
        except ValueError as exc:
            raise ValueError(f"Invalid resolved IP '{ip_str}' for {host}") from exc
        if not is_ip_global(parsed_ip):
            raise ValueError(f"Host {host} resolved to non-global IP: {parsed_ip}")
        if parsed_ip not in resolved:
            resolved.append(parsed_ip)

    if not resolved:
        raise ValueError(f"Host {host} did not resolve to any IP addresses")
    return resolved


def url_is_public_http(url: str, resolve_dns: bool = False) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in _ALLOWED_PORTS:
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
        return ip is not None and is_ip_global(ip)
    try:
        ip = ipaddress.ip_address(host)
        return is_ip_global(ip)
    except ValueError:
        pass
    if resolve_dns:
        try:
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            resolve_and_validate_host(host, port)
            return True
        except ValueError:
            return False
    return True


class PinningSyncBackend(SyncBackend):
    """SyncBackend that validates DNS results and pins TCP connections to verified global IPs."""

    def __init__(self, pinned_hosts: dict[str, str] | None = None) -> None:
        super().__init__()
        self.pinned_hosts = pinned_hosts or {}

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: typing.Iterable[SOCKET_OPTION] | None = None,
    ) -> NetworkStream:
        if socket_options is None:
            socket_options = []

        if host in self.pinned_hosts:
            target_ip = self.pinned_hosts[host]
        else:
            ips = resolve_and_validate_host(host, port)
            target_ip = str(ips[0])

        address = (target_ip, port)
        source_address = None if local_address is None else (local_address, 0)
        exc_map: ExceptionMapping = {
            socket.timeout: ConnectTimeout,
            OSError: ConnectError,
        }

        with map_exceptions(exc_map):
            sock = socket.create_connection(
                address,
                timeout,
                source_address=source_address,
            )
            for option in socket_options:
                sock.setsockopt(*option)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        return SyncStream(sock)


def create_pinned_client(
    timeout: float = 20.0,
    pinned_hosts: dict[str, str] | None = None,
    verify: bool = True,
) -> httpx.Client:
    transport = httpx.HTTPTransport(verify=verify)
    backend = PinningSyncBackend(pinned_hosts=pinned_hosts)
    transport._pool = httpcore.ConnectionPool(
        ssl_context=transport._pool._ssl_context,
        network_backend=backend,
    )
    return httpx.Client(timeout=timeout, transport=transport, follow_redirects=False)
