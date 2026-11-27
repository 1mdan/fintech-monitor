import pytest

from app.probes import parse_mono, parse_nbu, parse_privat


def test_parse_mono_ok():
    data = [
        {"currencyCodeA": 978, "currencyCodeB": 980, "rateBuy": 45.0, "rateSell": 46.0},
        {"currencyCodeA": 840, "currencyCodeB": 980, "rateBuy": 41.2, "rateSell": 41.8},
    ]
    assert parse_mono(data) == (41.2, 41.8)


def test_parse_mono_missing_pair():
    with pytest.raises(ValueError):
        parse_mono([{"currencyCodeA": 978, "currencyCodeB": 980}])


def test_parse_mono_broken_schema():
    with pytest.raises(KeyError):
        parse_mono([{"foo": "bar"}])


def test_parse_nbu_ok():
    assert parse_nbu([{"rate": 41.5}]) == (41.5, 41.5)


def test_parse_nbu_empty():
    with pytest.raises(IndexError):
        parse_nbu([])


def test_parse_privat_ok():
    data = [{"ccy": "USD", "base_ccy": "UAH", "buy": "41.1", "sale": "41.9"}]
    assert parse_privat(data) == (41.1, 41.9)