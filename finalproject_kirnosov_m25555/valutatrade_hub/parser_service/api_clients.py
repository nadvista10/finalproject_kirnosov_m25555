from datetime import datetime
import requests
from abc import ABC, abstractmethod
from valutatrade_hub.core.exceptions import ApiRequestError
from valutatrade_hub.parser_service.config import ParserConfig


class BaseApiClient(ABC):
    def __init__(self):
        self.vs_currency = ParserConfig.BASE_CURRENCY

    def fetch_rates(self) -> dict:
        try:
            response = self.get_responce()
            if response.status_code != 200:
                raise ApiRequestError(
                    f"CoinGecko API error: {response.status_code} {response.text}"
                )

            data = response.json()
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            result = self.convert_to_standard_format(data, timestamp)
            return result
        except requests.exceptions.RequestException as e:
            raise ApiRequestError(f"CoinGecko network error: {e}")

    @abstractmethod
    def get_responce():
        pass

    @abstractmethod
    def convert_to_standard_format(json, timestamp) -> dict:
        pass


class CoinGeckoClient(BaseApiClient):
    def __init__(self):
        super().__init__()
        self.crypto_map = ParserConfig.CRYPTO_ID_MAP
        self.crypto_codes = list(set(self.crypto_map.values()))
        self.reverse_crypto_map = {v: k for k, v in self.crypto_map.items()}
        self.request_params = {
            "ids": ",".join(self.crypto_codes),
            "vs_currencies": self.vs_currency.lower(),
        }

    def get_responce(self):
        return requests.get(
            ParserConfig.COINGECKO_URL,
            params=self.request_params,
            timeout=ParserConfig.REQUEST_TIMEOUT,
        )

    def convert_to_standard_format(self, data, timestamp) -> dict:
        result = {}
        for crypto_id, price_data in data.items():
            code = self.reverse_crypto_map.get(crypto_id)
            if not code:
                continue
            result[code] = {
                "rate": price_data[self.vs_currency.lower()],
                "updated_at": timestamp,
                "source": "CoinGecko",
            }
        return result


class ExchangeRateApiClient(BaseApiClient):
    def __init__(self):
        super().__init__()
        self.api_key = ParserConfig.EXCHANGERATE_API_KEY
        self.fiat_codes = list(ParserConfig.FIAT_CURRENCIES.keys())

    def get_responce(self):
        if not self.api_key:
            raise ApiRequestError("ExchangeRate API key is missing.")
        url = f"{ParserConfig.EXCHANGERATE_API_URL}/{self.api_key}/latest/{self.vs_currency}"
        return requests.get(url, timeout=ParserConfig.REQUEST_TIMEOUT)

    def convert_to_standard_format(self, data, timestamp) -> dict:
        result = {}
        if not data.get("result") == "success":
            raise ApiRequestError(
                f"ExchangeRate API error: {data.get('error-type', 'Unknown error')}"
            )
        rates = data.get("conversion_rates", {})
        for code in self.fiat_codes:
            if code in rates:
                result[code] = {
                    "rate": 1 / rates[code],
                    "updated_at": timestamp,
                    "source": "ExchangeRate-API",
                }
        return result
