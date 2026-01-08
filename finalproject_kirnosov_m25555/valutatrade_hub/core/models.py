import hashlib
from datetime import datetime
from typing import Dict

class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0):
        self.currency_code: str = currency_code
        self.balance = balance  # setter с валидацией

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
            raise ValueError("Недостаточно средств на балансе")
        self.balance -= amount

    def get_balance_info(self) -> str:
        return f"{self.currency_code}: {self.balance:.8f}"

    def _validate_amount(self, amount: float) -> None:
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount <= 0:
            raise ValueError("Сумма должна быть положительной")

class User:
    def __init__(
        self,
        user_id: int,
        username: str,
        password: str | None,
        salt: str,
        registration_date: datetime,
        hashed_password: str | None = None,
    ):
        """
        Если hashed_password передан явно — используется он (например, при десериализации из JSON).
        Если hashed_password не передан, а задан password — будет выполнено хеширование через change_password.
        Если оба не заданы — ValueError.
        """
        self._user_id: int = user_id
        self._salt: str = salt
        self._registration_date: datetime = registration_date
        self.username = username  # setter с валидацией
        if hashed_password is not None:
            self._hashed_password = hashed_password
        elif password is not None:
            self.change_password(password)
        else:
            raise ValueError("Необходимо передать либо password, либо hashed_password")

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, username: str) -> None:
        self._validate_username(username)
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
            "registration_date": self._registration_date.isoformat()
        }

    def change_password(self, new_password: str) -> None:
        self._validate_password(new_password)
        self._hashed_password = self._hash_password(new_password)

    def verify_password(self, password: str) -> bool:
        return self._hashed_password == self._hash_password(password)

    def _hash_password(self, password: str) -> str:
        hash_obj = hashlib.sha256()
        hash_obj.update((password + self._salt).encode('utf-8'))
        return hash_obj.hexdigest()

    def _validate_username(self, username: str) -> None:
        if not username:
            raise ValueError("Имя пользователя не может быть пустым")

    def _validate_password(self, password: str) -> None:
        if len(password) < 6:
            raise ValueError("Пароль должен быть не короче 6 символов")
        
class Portfolio:
    def __init__(self, user_id: int, wallets: dict[str, Wallet] | None = None):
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
            raise KeyError(f"Кошелёк для {currency_code} не найден")
        return self._wallets[currency_code]

    def get_total_value(self, base_currency: str = 'USD') -> float:
        # Фиктивные курсы
        exchange_rates = {
            'USD': 1.0,
            'EUR': 1.1,
            'BTC': 40000.0,
            'ETH': 2000.0
        }
        
        total = 0.0
        for code, wallet in self._wallets.items():
            rate = exchange_rates.get(code, 1.0) / exchange_rates.get(base_currency, 1.0)
            total += wallet.balance * rate
        return total