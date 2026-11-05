import ipaddress
import socket
from unittest.mock import patch

import pytest

from app.services.ssrf import (
    PinningSyncBackend,
    is_ip_global,
    resolve_and_validate_host,
    url_is_public_http,
)


def test_blocks_loopback_and_file():
    assert url_is_public_http("http://127.0.0.1/secret") is False
    assert url_is_public_http("http://localhost/x") is False
    assert url_is_public_http("file:///etc/passwd") is False
    assert url_is_public_http("http://10.0.0.5/x") is False


def test_allows_public_https():
    assert url_is_public_http("https://example.test/affidavit") is True


def test_blocks_docker_and_numeric_loopback():
    assert url_is_public_http("http://db/secret") is False
    assert url_is_public_http("http://host.docker.internal/x") is False
    assert url_is_public_http("http://2130706433/") is False
    assert url_is_public_http("http://127.1/") is False


def test_is_ip_global_rejects_special_ranges():
    assert is_ip_global(ipaddress.ip_address("127.0.0.1")) is False
    assert is_ip_global(ipaddress.ip_address("10.0.0.1")) is False
    assert is_ip_global(ipaddress.ip_address("172.16.0.1")) is False
    assert is_ip_global(ipaddress.ip_address("192.168.1.1")) is False
    assert is_ip_global(ipaddress.ip_address("169.254.169.254")) is False
    assert is_ip_global(ipaddress.ip_address("::1")) is False
    assert is_ip_global(ipaddress.ip_address("::ffff:127.0.0.1")) is False
    assert is_ip_global(ipaddress.ip_address("::ffff:10.0.0.1")) is False
    assert is_ip_global(ipaddress.ip_address("0.0.0.0")) is False

    assert is_ip_global(ipaddress.ip_address("93.184.216.34")) is True
    assert is_ip_global(ipaddress.ip_address("2606:2800:220:1:248:1893:25c8:1946")) is True


def test_resolve_and_validate_host_rejects_rebinding():
    with patch("socket.getaddrinfo") as mock_dns:
        # Mock DNS returning private IP
        mock_dns.return_value = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 80))]
        with pytest.raises(ValueError, match="non-global IP"):
            resolve_and_validate_host("rebind.example.com", 80)

    with patch("socket.getaddrinfo") as mock_dns:
        # Mock DNS returning public IP
        mock_dns.return_value = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 80))]
        ips = resolve_and_validate_host("valid.example.com", 80)
        assert len(ips) == 1
        assert str(ips[0]) == "93.184.216.34"


def test_resolve_and_validate_host_rejects_docker_and_internal():
    with pytest.raises(ValueError, match="Single-label host"):
        resolve_and_validate_host("db", 5432)
    with pytest.raises(ValueError, match="Blocked host"):
        resolve_and_validate_host("localhost", 80)
    with pytest.raises(ValueError, match="Blocked host"):
        resolve_and_validate_host("host.docker.internal", 80)
    with pytest.raises(ValueError, match="Blocked internal domain"):
        resolve_and_validate_host("service.local", 80)


def test_pinning_sync_backend_uses_pinned_target():
    backend = PinningSyncBackend(pinned_hosts={"pinned.example.com": "93.184.216.34"})
    with patch("socket.create_connection") as mock_connect:
        mock_sock = socket.socket()
        mock_connect.return_value = mock_sock
        try:
            backend.connect_tcp("pinned.example.com", 80)
            mock_connect.assert_called_once()
            called_addr = mock_connect.call_args[0][0]
            assert called_addr == ("93.184.216.34", 80)
        finally:
            mock_sock.close()


def test_blocked_ports_and_cgnat():
    from app.services.ssrf import url_is_public_http

    # Block internal admin ports (Redis 6379, Postgres 5432, SSH 22)
    assert not url_is_public_http("http://example.com:6379/data")
    assert not url_is_public_http("http://example.com:5432/db")
    assert not url_is_public_http("http://example.com:22/ssh")

    # Allowed HTTP / HTTPS ports
    assert url_is_public_http("http://example.com:80/data")
    assert url_is_public_http("https://example.com:443/data")

    # Block Carrier-Grade NAT (100.64.0.0/10)
    assert not url_is_public_http("http://100.64.0.1/meta")
