import os
from dataclasses import dataclass

#@dataclass
class ParserConfig:
    # Ключ загружается из переменной окружения
    EXCHANGERATE_API_KEY: str = os.getenv("EXCHANGERATE_API_KEY")

    # Эндпоинты
    COINGECKO_URL: str = "https://api.coingecko.com/api/v3/simple/price"
    EXCHANGERATE_API_URL: str = "https://v6.exchangerate-api.com/v6"

    # Списки валют
    BASE_CURRENCY: str = "USD"
    FIAT_CURRENCIES: dict = {
        "USD": ("USD", "United States Dollar", "United States"),
        "EUR": ("EUR", "Euro", "European Union"),
    }
    CRYPTO_CURRENCIES: dict = {
        "BTC": ("BTC", "Bitcoin", "SHA-256", 8.5e11),
        "ETH": ("ETH", "Ethereum", "Ethash", 4.0e11),
    }
    CRYPTO_ID_MAP: dict = {
        "BTC": "bitcoin",
        "ETH": "ethereum"
    }
    

    # Пути
    RATES_FILE_PATH: str = "data/rates.json"
    HISTORY_FILE_PATH: str = "data/exchange_rates.json"
    PORTFOLIOS_FILE_PATH: str = "data/portfolios.json"
    USERS_FILE_PATH: str = "data/users.json"

    # Сетевые параметры
    REQUEST_TIMEOUT: int = 10