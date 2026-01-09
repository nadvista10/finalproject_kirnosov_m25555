from abc import ABC, abstractmethod
from valutatrade_hub.core.exceptions import CurrencyNotFoundError
from valutatrade_hub.core.utils import hash_password
from datetime import datetime
from typing import Dict, Optional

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

class Wallet:
    """
    Класс для представления кошелька с определённой валютой и балансом.
    """
    def __init__(self, currency_code: str, balance: float = 0.0) -> None:
        """
        Инициализация кошелька.
        :param currency_code: Код валюты (например, 'USD')
        :param balance: Начальный баланс
        """
        self.currency_code: str = currency_code
        self.balance = balance  # setter с валидацией

    @property
    def balance(self) -> float:
        """Текущий баланс кошелька."""
        return self._balance

    @balance.setter
    def balance(self, value: float) -> None:
        self._validate_amount(value)
        self._balance = float(value)

    def deposit(self, amount: float) -> None:
        """Пополнить баланс на сумму amount."""
        self._validate_amount(amount)
        self.balance += amount

    def withdraw(self, amount: float) -> None:
        """Снять сумму amount с баланса."""
        self._validate_amount(amount)
        if amount > self.balance:
            raise ValueError("Недостаточно средств на балансе")
        self.balance -= amount

    def get_balance_info(self) -> str:
        """Получить информацию о балансе."""
        return f"{self.currency_code}: {self.balance:.8f}"

    def _validate_amount(self, amount: float) -> None:
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount < 0:
            raise ValueError("Сумма должна быть положительной")

class User:
    """
    Класс пользователя системы.
    """
    def __init__(
        self,
        user_id: int,
        username: str,
        salt: str,
        registration_date: datetime,
        hashed_password: str,
    ) -> None:
        """
        Создать пользователя с заданными параметрами.
        :param user_id: ID пользователя
        :param username: Имя пользователя
        :param salt: Соль для хеширования пароля
        :param registration_date: Дата регистрации
        :param hashed_password: Хеш пароля
        """
        self._user_id: int = user_id
        self._salt: str = salt
        self._registration_date: datetime = registration_date
        self.username = username  # setter с валидацией
        self._hashed_password = hashed_password

    @property
    def user_id(self) -> int:
        """ID пользователя."""
        return self._user_id

    @property
    def username(self) -> str:
        """Имя пользователя."""
        return self._username

    @username.setter
    def username(self, username: str) -> None:
        self._validate_username(username)
        self._username = username

    @property
    def hashed_password(self) -> str:
        """Хеш пароля пользователя."""
        return self._hashed_password

    @property
    def salt(self) -> str:
        """Соль пользователя для хеширования пароля."""
        return self._salt

    @property
    def registration_date(self) -> datetime:
        """Дата регистрации пользователя."""
        return self._registration_date

    def get_user_info(self) -> Dict[str, str]:
        """Получить информацию о пользователе в виде словаря."""
        return {
            "user_id": str(self._user_id),
            "username": self._username,
            "salt": self._salt,
            "registration_date": self._registration_date.isoformat()
        }

    def change_password(self, new_password: str) -> None:
        """Изменить пароль пользователя."""
        self._validate_password(new_password)
        self._hashed_password = hash_password(new_password, self._salt)

    def verify_password(self, password: str) -> bool:
        """Проверить пароль пользователя."""
        return self._hashed_password == hash_password(password, self._salt)

    def _validate_username(self, username: str) -> None:
        if not username:
            raise ValueError("Имя пользователя не может быть пустым")

    def _validate_password(self, password: str) -> None:
        if len(password) < 6:
            raise ValueError("Пароль должен быть не короче 6 символов")
        
class Portfolio:
    """
    Класс портфеля пользователя, содержащий набор кошельков.
    """
    def __init__(self, user_id: int, wallets: Optional[dict[str, Wallet]] = None) -> None:
        """
        :param user_id: ID пользователя
        :param wallets: Словарь кошельков пользователя
        """
        self._user_id: int = user_id
        self._wallets: dict[str, Wallet] = wallets.copy() if wallets else {}

    @property
    def user_id(self) -> int:
        """ID пользователя-владельца портфеля."""
        return self._user_id

    @property
    def wallets(self) -> dict[str, Wallet]:
        """Словарь кошельков пользователя."""
        return self._wallets.copy()

    def add_currency(self, currency_code: str) -> None:
        """Добавить новый кошелёк для указанной валюты."""
        if currency_code in self._wallets:
            raise ValueError(f"Кошелёк для {currency_code} уже существует")
        self._wallets[currency_code] = Wallet(currency_code)

    def get_wallet(self, currency_code: str) -> Wallet:
        """Получить кошелёк по коду валюты."""
        if currency_code not in self._wallets:
            raise KeyError(f"Кошелёк для {currency_code} не найден")
        return self._wallets[currency_code]

    def get_total_value(self, base_currency: str = 'USD') -> float:
        """
        Получить общую стоимость портфеля в базовой валюте.
        :param base_currency: Базовая валюта для пересчёта
        :return: Общая стоимость
        """
        from valutatrade_hub.core.usecases import get_exchange_rates  # ленивый импорт для избежания циклической зависимости
        exchange_rates = get_exchange_rates()
        total = 0.0
        for code, wallet in self._wallets.items():
            rate = exchange_rates.get(code, 1.0) / exchange_rates.get(base_currency, 1.0)
            total += wallet.balance * rate
        return total