from app.services.extract import extract_text


def test_html_content_type_with_charset_strips_tags():
    html = b"<html><p>Director of AK Holdings.</p></html>"
    text, error = extract_text(html, "text/html; charset=utf-8", "page")
    assert error is None
    assert "Director of AK Holdings" in text
    assert "<html>" not in text
