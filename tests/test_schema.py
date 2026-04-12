# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from chktm.schema import is_live, normalize, parse_date, parse_registration_number


class TestNormalize:
    def test_lowercase(self):
        assert normalize("HELLO") == "hello"

    def test_strip_whitespace(self):
        assert normalize("Hella Energy") == "hellaenergy"

    def test_strip_hyphens(self):
        assert normalize("hella-energy") == "hellaenergy"

    def test_combined(self):
        assert normalize("HELLA - ENERGY") == "hellaenergy"

    def test_empty(self):
        assert normalize("") == ""


class TestIsLive:
    def test_live_status_codes(self):
        for code in ("100", "200", "300", "400", "500", "700", "800"):
            assert is_live(code) is True, f"Expected {code} to be live"

    def test_dead_abandoned(self):
        for code in ("600", "602", "650", "699"):
            assert is_live(code) is False, f"Expected {code} to be dead"

    def test_dead_expired(self):
        for code in ("900", "950", "999"):
            assert is_live(code) is False, f"Expected {code} to be dead"

    def test_none_defaults_live(self):
        assert is_live(None) is True

    def test_empty_defaults_live(self):
        assert is_live("") is True


class TestParseDate:
    def test_normal_date(self):
        assert parse_date("20200115") == "2020-01-15"

    def test_zeros(self):
        assert parse_date("00000000") is None

    def test_none(self):
        assert parse_date(None) is None

    def test_empty(self):
        assert parse_date("") is None


class TestParseRegistrationNumber:
    def test_normal(self):
        assert parse_registration_number("1234567") == "1234567"

    def test_zeros(self):
        assert parse_registration_number("0000000") is None

    def test_none(self):
        assert parse_registration_number(None) is None
