from app.services.ssrf import url_is_public_http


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
