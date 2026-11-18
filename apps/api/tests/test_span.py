from app.services.graph_extract import verified_span


def test_a_span_is_kept_only_when_it_is_an_exact_slice() -> None:
    text = "Arun Kumar owns Property X.\n"
    quote = "Arun Kumar owns Property X."
    found = verified_span(text, quote)
    assert found == (0, len(quote))
    start, end = found
    assert text[start:end] == quote


def test_a_span_that_is_not_in_the_document_is_rejected() -> None:
    text = "Arun Kumar owns Property X."
    assert verified_span(text, "Arun Kumar owns Property Y.") is None
