import pytest

from utils.text import clean_text, looks_like_email, normalize_email


def test_clean_text():
    assert clean_text("  oi  ") == "oi"
    assert clean_text(None) == ""


def test_normalize_email():
    assert normalize_email("  ANA@Example.COM ") == "ana@example.com"
    assert normalize_email(None) == ""


@pytest.mark.parametrize("value,expected", [("a@b.com", True), ("", False), ("sem-arroba", False), ("@b.com", False), ("a@", False), ("a@@b.com", False)])
def test_looks_like_email(value, expected):
    assert looks_like_email(value) is expected
