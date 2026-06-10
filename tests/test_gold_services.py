import unittest
from decimal import Decimal

from extended import format_number
from gold_services import fetch_gold_prices, parse_positive_decimal


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        return None

    def json(self):
        return self.data


class FakeSession:
    def __init__(self, responses):
        self.responses = iter(responses)

    def get(self, *_args, **_kwargs):
        return FakeResponse(next(self.responses))


class GoldServicesTests(unittest.TestCase):
    def test_parse_positive_decimal_accepts_commas(self):
        self.assertEqual(parse_positive_decimal("1,234.50", "Price"), Decimal("1234.50"))

    def test_parse_positive_decimal_rejects_non_positive_values(self):
        for value in ("", "abc", "0", "-1", "NaN"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_positive_decimal(value, "Price")

    def test_uses_metalprice_as_fallback(self):
        session = FakeSession([
            {},
            {},
            {"success": True, "timestamp": 1, "rates": {"USD": 3100, "MMK": 6200000, "THB": 100000}}
        ])
        prices = fetch_gold_prices("key", session)
        self.assertEqual(prices.source, "MetalpriceAPI")
        self.assertEqual(prices.usd_per_gram, Decimal("3100") / Decimal("31.1035"))

    def test_keyless_fallback(self):
        session = FakeSession([
            {"price": 3100, "updatedAt": "2026-06-10T00:00:00Z"},
            {"result": "success", "rates": {"MMK": 2000, "THB": 30}},
        ])
        prices = fetch_gold_prices(None, session)
        self.assertEqual(prices.source, "Gold API + ExchangeRate-API")
        self.assertEqual(prices.mmk_per_gram, prices.usd_per_gram * Decimal("2000"))

    def test_partial_negative_input_is_preserved(self):
        self.assertEqual(format_number("-"), "-")


if __name__ == "__main__":
    unittest.main()
