from abc import ABC, abstractmethod
from valutatrade_hub.core.exceptions import CurrencyNotFoundError
from valutatrade_hub.parser_service.config import ParserConfig

class Currency(ABC):
    """
    Абстрактный базовый класс для валют.
    """
    def __init__(self, code: str, name: str) -> None:
        self.code = self._validate_code(code)
        self.name = self._validate_name(name)

    @staticmethod
    def _validate_code(code: str) -> str:
        if not isinstance(code, str):
            raise ValueError("Currency code must be a string")
        code = code.upper().strip()
        if not (2 <= len(code) <= 5) or " " in code:
            raise ValueError("Currency code must be 2-5 uppercase letters, no spaces")
        return code

    @staticmethod
    def _validate_name(name: str) -> str:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Currency name must be a non-empty string")
        return name.strip()

    @abstractmethod
    def get_display_info(self) -> str:
        pass

class FiatCurrency(Currency):
    def __init__(self, code: str, name: str, issuing_country: str) -> None:
        super().__init__(code, name)
        self.issuing_country = self._validate_country(issuing_country)

    @staticmethod
    def _validate_country(issuing_country: str) -> str:
        if not isinstance(issuing_country, str) or not issuing_country.strip():
            raise ValueError("issuing_country must be a non-empty string")
        return issuing_country.strip()
    
    def get_display_info(self) -> str:
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"

class CryptoCurrency(Currency):
    def __init__(self, code: str, name: str, algorithm: str, market_cap: float) -> None:
        super().__init__(code, name)
        self.algorithm = self._validate_algorithm(algorithm)
        self.market_cap = self._validate_market_cap(market_cap)

    @staticmethod
    def _validate_algorithm(algorithm: str) -> str:
        if not isinstance(algorithm, str) or not algorithm.strip():
            raise ValueError("algorithm must be a non-empty string")
        return algorithm.strip()
    
    @staticmethod
    def _validate_market_cap(market_cap: float) -> float:
        if not isinstance(market_cap, (int, float)) or market_cap < 0:
            raise ValueError("market_cap must be a non-negative number")
        return float(market_cap)
    
    def get_display_info(self) -> str:
        return f"[CRYPTO] {self.code} — {self.name} (Algo: {self.algorithm}, MCAP: {self.market_cap:.2e})"

_currencies_db = {}
for code, params in ParserConfig.FIAT_CURRENCIES.items():
    _currencies_db[code] = FiatCurrency(*params)
for code, params in ParserConfig.CRYPTO_CURRENCIES.items():
    _currencies_db[code] = CryptoCurrency(*params)

def get_currency(code: str):
    code = code.upper().strip()
    if code not in _currencies_db:
        raise CurrencyNotFoundError(code)
    return _currencies_db[code]