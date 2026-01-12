import hashlib
from valutatrade_hub.core.exceptions import (
    InsufficientFundsError,
    UserBadPasswordError,
    UserBadUsernameError,
    WalletNotFoundError,
)
from datetime import datetime
from typing import Dict, Optional


class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0) -> None:
        self.currency_code: str = currency_code
        self.balance = balance

    @property
    def balance(self) -> float:
        return self._balance

    @balance.setter
    def balance(self, value: float) -> None:
        self._validate_amount(value)
        self._balance = float(value)

    def deposit(self, amount: float) -> None:
        self._validate_amount(amount)
        self.balance += amount

    def withdraw(self, amount: float) -> None:
        self._validate_amount(amount)
        if amount > self.balance:
            raise InsufficientFundsError(self.balance, amount, self.currency_code)
        self.balance -= amount

    def get_balance_info(self) -> str:
        return f"{self.currency_code}: {self.balance:.8f}"

    def _validate_amount(self, amount: float) -> None:
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount < 0:
            raise ValueError("Сумма должна быть положительной")


class User:
    def __init__(
        self,
        user_id: int,
        username: str,
        salt: str,
        registration_date: datetime,
        hashed_password: str,
    ) -> None:
        self._user_id: int = user_id
        self._salt: str = salt
        self._registration_date: datetime = registration_date
        self.username = username
        self._hashed_password = hashed_password

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, username: str) -> None:
        User.validate_username(username)
        self._username = username

    @property
    def hashed_password(self) -> str:
        return self._hashed_password

    @property
    def salt(self) -> str:
        return self._salt

    @property
    def registration_date(self) -> datetime:
        return self._registration_date

    def get_user_info(self) -> Dict[str, str]:
        return {
            "user_id": str(self._user_id),
            "username": self._username,
            "salt": self._salt,
            "registration_date": self._registration_date.isoformat(),
        }

    def change_password(self, new_password: str) -> None:
        User._validate_password(new_password)
        self._hashed_password = User.hash_password(new_password, self._salt)

    def verify_password(self, password: str) -> bool:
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
        hash_obj = hashlib.sha256()
        hash_obj.update((password + salt).encode("utf-8"))
        return hash_obj.hexdigest()


class Portfolio:
    def __init__(
        self, user_id: int, wallets: Optional[dict[str, Wallet]] = None
    ) -> None:
        self._user_id: int = user_id
        self._wallets: dict[str, Wallet] = wallets.copy() if wallets else {}

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def wallets(self) -> dict[str, Wallet]:
        return self._wallets.copy()

    def add_currency(self, currency_code: str) -> None:
        if currency_code in self._wallets:
            raise ValueError(f"Кошелёк для {currency_code} уже существует")
        self._wallets[currency_code] = Wallet(currency_code)

    def get_wallet(self, currency_code: str) -> Wallet:
        if currency_code not in self._wallets:
            raise WalletNotFoundError(currency_code)
        return self._wallets[currency_code]

    def get_total_value(self, base_currency: str = "USD") -> float:
        from valutatrade_hub.core.usecases import RatesManager

        exchange_rates = RatesManager().get_exchange_rates_full()
        total = 0.0
        for code, wallet in self._wallets.items():
            rate = exchange_rates[code]["rate"] / exchange_rates[base_currency]["rate"]
            total += wallet.balance * rate
        return total
