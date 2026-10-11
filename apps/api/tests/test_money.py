from app.services.money import crore_to_inr


def test_crore_to_inr_whole_numbers():
    assert crore_to_inr("1") == "10000000"
    assert crore_to_inr("5") == "50000000"
    assert crore_to_inr("12") == "120000000"


def test_crore_to_inr_fraction():
    assert crore_to_inr("0.5") == "5000000"
