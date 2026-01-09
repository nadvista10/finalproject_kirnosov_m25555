import hashlib
from valutatrade_hub.core.exceptions import InsufficientFundsError, UserBadPasswordError, UserBadUsernameError, WalletNotFoundError
from datetime import datetime
from typing import Dict, Optional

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
            raise InsufficientFundsError(self.balance, amount, self.currency_code)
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
        User.validate_username(username)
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
        User._validate_password(new_password)
        self._hashed_password = User.hash_password(new_password, self._salt)

    def verify_password(self, password: str) -> bool:
        """Проверить пароль пользователя."""
        return self._hashed_password == User.hash_password(password, self._salt)

    @staticmethod
    def validate_username(username: str) -> None:
        if not username:
            raise UserBadUsernameError()

    @staticmethod
    def validate_password(password: str) -> None:
        if len(password) < 4:
            raise UserBadPasswordError()
    
    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        """
        Односторонний хеш пароля с солью (sha256).
        :param password: Открытый пароль
        :param salt: Соль
        :return: Хеш пароля с солью
        """
        hash_obj = hashlib.sha256()
        hash_obj.update((password + salt).encode('utf-8'))
        return hash_obj.hexdigest()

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
            raise WalletNotFoundError(currency_code)
        return self._wallets[currency_code]

    def get_total_value(self, base_currency: str = 'USD') -> float:
        """
        Получить общую стоимость портфеля в базовой валюте.
        :param base_currency: Базовая валюта для пересчёта
        :return: Общая стоимость
        """
        from valutatrade_hub.core.usecases import RatesManager
        exchange_rates = RatesManager().get_exchange_rates_full()
        total = 0.0
        for code, wallet in self._wallets.items():
            rate = exchange_rates[code]["rate"] / exchange_rates[base_currency]["rate"]
            total += wallet.balance * rate
        return total