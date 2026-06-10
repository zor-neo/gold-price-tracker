from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import requests

GRAMS_PER_TROY_OUNCE = Decimal("31.1035")
TIKAL_TO_GRAM = Decimal("16.3293")
METALPRICE_URL = "https://api.metalpriceapi.com/v1/latest"
GOLD_API_URL = "https://api.gold-api.com/price/XAU"
EXCHANGE_RATE_URL = "https://open.er-api.com/v6/latest/USD"


class PriceServiceError(RuntimeError):
    pass


@dataclass(frozen=True)
class GoldPrices:
    usd_per_gram: Decimal
    mmk_per_gram: Decimal
    thb_per_gram: Decimal
    source: str
    updated_at: datetime


def parse_positive_decimal(value, field_name):
    cleaned = value.replace(",", "").strip()
    try:
        number = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if not number.is_finite() or number <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return number


def _get_json(session, url, **kwargs):
    try:
        response = session.get(url, timeout=15, **kwargs)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PriceServiceError(f"Could not fetch prices from {url}: {exc}") from exc


def _timestamp(value):
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError, OSError):
        return datetime.now(timezone.utc)


def fetch_metalprice_prices(api_key, session=requests):
    if not api_key:
        raise PriceServiceError("MetalpriceAPI key is not configured.")

    data = _get_json(
        session,
        METALPRICE_URL,
        params={"api_key": api_key, "base": "XAU", "currencies": "USD,MMK,THB"},
    )
    if not data.get("success"):
        raise PriceServiceError(str(data.get("error") or "MetalpriceAPI returned an error."))

    try:
        rates = data["rates"]
        return GoldPrices(
            Decimal(str(rates["USD"])) / GRAMS_PER_TROY_OUNCE,
            Decimal(str(rates["MMK"])) / GRAMS_PER_TROY_OUNCE,
            Decimal(str(rates["THB"])) / GRAMS_PER_TROY_OUNCE,
            "MetalpriceAPI",
            _timestamp(data.get("timestamp")),
        )
    except (KeyError, InvalidOperation) as exc:
        raise PriceServiceError("MetalpriceAPI returned incomplete price data.") from exc


def fetch_keyless_prices(session=requests):
    gold_data = _get_json(session, GOLD_API_URL)
    fx_data = _get_json(session, EXCHANGE_RATE_URL)

    if fx_data.get("result") != "success":
        raise PriceServiceError("ExchangeRate-API returned an error.")

    try:
        usd_per_ounce = Decimal(str(gold_data["price"]))
        usd_per_gram = usd_per_ounce / GRAMS_PER_TROY_OUNCE
        rates = fx_data["rates"]
        return GoldPrices(
            usd_per_gram,
            usd_per_gram * Decimal(str(rates["MMK"])),
            usd_per_gram * Decimal(str(rates["THB"])),
            "Gold API + ExchangeRate-API",
            datetime.fromisoformat(gold_data["updatedAt"].replace("Z", "+00:00")),
        )
    except (KeyError, InvalidOperation, ValueError) as exc:
        raise PriceServiceError("The keyless APIs returned incomplete price data.") from exc


def fetch_gold_prices(api_key=None, session=requests):
    errors = []
    try:
        return fetch_keyless_prices(session)
    except PriceServiceError as exc:
        errors.append(str(exc))
    if api_key:
        try:
            return fetch_metalprice_prices(api_key, session)
        except PriceServiceError as exc:
            errors.append(str(exc))
    raise PriceServiceError(" No fallback succeeded. ".join(errors))
