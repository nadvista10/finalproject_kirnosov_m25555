import json
import os
import random
import string
from datetime import datetime
from typing import Any, Optional
from valutatrade_hub.core.exceptions import CurrencyNotFoundError, UserAlreadyExistsError, UserBadPasswordError, UserNotFoundError
from valutatrade_hub.core.models import User, Portfolio, Wallet
from valutatrade_hub.decorators import log_action_simple
from valutatrade_hub.infra.settings import SettingsLoader

class UsersManager:
    _dataPath : str = None
    _instance : UsersManager = None
    _cache: list[User] | None = None
    _loginned_user : User = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._dataPath is None:
            self._dataPath = SettingsLoader().get("users_path", 'data/users.json')
        if self._cache is None:
            self._cache = self._load_users()

    def _load_users(self) -> list[User]:
        data = _load_json(self._dataPath)
        result = [self._deserialize_user(u) for u in data]
        return result

    @log_action_simple(hidden_params=["password"])
    def register_user(self,username: str, password: str) -> User:
        """
        Зарегистрировать нового пользователя.
        :param username: Имя пользователя
        :param password: Пароль
        :return: (код результата, User или None)
        """
        if any(u.username == username for u in self._cache):
            raise UserAlreadyExistsError(username)
        
        User.validate_password(password)
        User.validate_username(username)

        user_id = max([u.user_id for u in self._cache], default=0) + 1
        salt = self._generate_salt()
        hashed = User.hash_password(password, salt)

        user = User(user_id, username, salt, datetime.now(), hashed)
        self._cache.append(user)
        _save_json(self._dataPath, [self._serialize_user(u) for u in self._cache])
        return user 
    
    @log_action_simple(hidden_params=["password"])
    def login_user(self, username: str, password: str) -> User:
        """
        Аутентифицировать пользователя.
        :param username: Имя пользователя
        :param password: Пароль
        :return: (код результата, User или None)
        """
        user = next((u for u in self._cache if u.username == username), None)

        if not user:
            raise UserNotFoundError(username)
        if not user.verify_password(password):
            raise UserBadPasswordError()
        
        self._loginned_user = user
        return user
    
    def get_loginned_user(self) -> Optional[User]:
        """
        Получить текущего аутентифицированного пользователя.
        :return: User или None
        """
        return self._loginned_user

    def _generate_salt(self,length: int = 8) -> str:
        """
        Сгенерировать случайную строку-соль.
        :param length: Длина соли
        :return: Строка
        """
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

    def _deserialize_user(self, data: dict) -> User:
        """
        Десериализовать пользователя из словаря.
        :param data: Словарь с данными пользователя
        :return: User
        """
        return User(
            user_id=data['user_id'],
            username=data['username'],
            salt=data['salt'],
            registration_date=datetime.fromisoformat(data['registration_date']),
            hashed_password=data['hashed_password']
        )

    def _serialize_user(self, user: User) -> dict:
        """
        Сериализовать пользователя в словарь.
        :param user: User
        :return: dict
        """
        return {
            'user_id': user.user_id,
            'username': user.username,
            'hashed_password': user.hashed_password,
            'salt': user.salt,
            'registration_date': user.registration_date.isoformat()
        }

class RatesManager:
    _dataPath : str = None
    _instance : RatesManager = None
    _cache : dict[str, dict] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._dataPath is None:
            self._dataPath = SettingsLoader().get("rates_path", 'data/rates.json')
        if self._cache is None:
            self._cache = self._load_rates()

    def _load_rates(self) -> dict[str, dict]:
        data = _load_json(self._dataPath)
        return data
    
    def get_exchange_rates_full(self, max_age_sec: int = 300) -> dict:
        now = datetime.now()
        for code, val in list(self._cache.items()):
            if isinstance(val, dict) and "date" in val:
                try:
                    dt = datetime.fromisoformat(val["date"])
                    if (now - dt).total_seconds() > max_age_sec:
                        self._cache[code] = self._update_currency_rate(code)
                        _save_json(self._dataPath, self._cache)
                except Exception:
                    self._cache[code] = self._update_currency_rate(code)
                    _save_json(self._dataPath, self._cache)
            else:
                self._cache[code] = self._update_currency_rate(code)
                _save_json(self._dataPath, self._cache)
        return self._cache
    
    def _update_currency_rate(self, code: str) -> dict[str, str | float]:
        """
        Заглушка: возвращает курс 0 и текущую дату для указанной валюты.
        :param code: Код валюты (например, 'USD')
        :return: (курс, дата)
        """
        code = code.upper().strip()
        rate = self._cache[code]["rate"]
        return {"rate": rate , "date": datetime.now().isoformat(sep=" ", timespec="seconds")}

class PortfoliosManager:
    _dataPath : str = None
    _instance : PortfoliosManager = None
    _cache : list[Portfolio] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._dataPath is None:
            self._dataPath = SettingsLoader().get("portfolios_path", 'data/portfolios.json')
        if self._cache is None:
            self._cache = self._load_portfolio()
    
    def _load_portfolio(self) -> list[Portfolio]:
        data = _load_json(self._dataPath)
        result = [self._deserialize_portfolio(p) for p in data]
        return result

    def _deserialize_portfolio(self, data: dict) -> Portfolio:
        """
        Десериализовать портфель из словаря.
        :param data: dict
        :return: Portfolio
        """
        wallets = {code: self._deserialize_wallet(w, code) for code, w in data.get('wallets', {}).items()}
        return Portfolio(
            user_id=data['user_id'],
            wallets=wallets
        )

    def _serialize_portfolio(self, portfolio: Portfolio) -> dict:
        """
        Сериализовать портфель в словарь.
        :param portfolio: Portfolio
        :return: dict
        """
        return {
            'user_id': portfolio.user_id,
            'wallets': {code: self._serialize_wallet(w) for code, w in portfolio.wallets.items()}
        }

    def _deserialize_wallet(self, data: dict, code:str) -> Wallet:
        """
        Десериализовать кошелёк из словаря.
        :param data: dict
        :return: Wallet
        """
        return Wallet(
            currency_code=code,
            balance=data.get('balance', 0.0)
        )

    def _serialize_wallet(self, wallet: Wallet) -> dict:
        """
        Сериализовать кошелёк в словарь.
        :param wallet: Wallet
        :return: dict
        """
        return {
            'balance': wallet.balance
        }

    def get_user_portfolio(self, user_id: int) -> Optional[Portfolio]:
        """
        Получить портфель пользователя по user_id.
        :param user_id: ID пользователя
        :return: Portfolio или None
        """
        return self._get_or_create_portfolio(user_id)

    def _get_or_create_portfolio(self, user_id: int) -> Portfolio:
        """
        Получить портфель пользователя из списка или создать новый, если не найден.
        :param user_id: ID пользователя
        :param portfolios: Список портфелей
        :return: Portfolio
        """
        for p in self._cache:
            if p.user_id == user_id:
                return p
        portfolio = Portfolio(user_id, {})
        self._cache.append(portfolio)
        _save_json(self._dataPath, [self._serialize_portfolio(p) for p in self._cache])

        return portfolio

    def _get_or_create_wallet(self, user_id: int, currency: str) -> Wallet:
        """
        Получить кошелёк по валюте или создать новый, если не найден.
        """
        portfolio = self._get_or_create_portfolio(user_id)
        wallets = portfolio.wallets
        if not currency in wallets:
            portfolio.add_currency(currency)
        return portfolio.get_wallet(currency)

    @log_action_simple()
    def buy_currency(self, user_id: int, currency: str, amount: float) -> dict:
        """
        Купить валюту для пользователя. Возвращает (код, детали) — код результата и dict с деталями (или None).
        :param user_id: ID пользователя
        :param currency: Код валюты
        :param amount: Количество валюты
        :return: (код, детали или None)
        """
        if amount <= 0:
            raise ValueError("Количество должно быть положительным")
        
        rates = RatesManager().get_exchange_rates_full()
        if not currency in rates:
            raise CurrencyNotFoundError(currency)
        rate = rates[currency]["rate"]
        
        wallet = self._get_or_create_wallet(user_id, currency)

        before = wallet.balance
        wallet.deposit(amount)

        _save_json(self._dataPath, [self._serialize_portfolio(p) for p in self._cache])

        return {
            "currency": currency,
            "amount": amount,
            "rate": rate,
            "before": before,
            "after": wallet.balance,
            "cost": amount * rate
        }

    @log_action_simple()
    def sell_currency(self, user_id: int, currency: str, amount: float) -> dict:
        """
        Продать валюту пользователя. Возвращает (код, детали) — код результата и dict с деталями (или None).
        :param user_id: ID пользователя
        :param currency: Код валюты
        :param amount: Количество валюты
        :return: (код, детали или None)
        """
        if amount <= 0:
            raise ValueError("Количество должно быть положительным")
        
        rates = RatesManager().get_exchange_rates_full()
        if not currency in rates:
            raise CurrencyNotFoundError(currency)
        rate = rates[currency]["rate"]

        portfolio = self._get_or_create_portfolio(user_id)
        wallet = portfolio.get_wallet(currency)

        before = wallet.balance
        wallet.withdraw(amount)

        proceeds = amount * rate
        usd_before = usd_after = None

        if currency != "USD":
            usd_wallet = self._get_or_create_wallet(user_id, "USD")
            usd_before = usd_wallet.balance
            usd_wallet.deposit(proceeds)
            usd_after = usd_wallet.balance

        _save_json(self._dataPath, [self._serialize_portfolio(p) for p in self._cache])
        return {
            "currency": currency,
            "amount": amount,
            "rate": rate,
            "before": before,
            "after": wallet.balance,
            "proceeds": proceeds,
            "usd_before": usd_before,
            "usd_after": usd_after
        }

def _load_json(path: str) -> Any:
    """
    Загрузить данные из JSON-файла по указанному пути.
    :param path: Путь к файлу
    :return: Данные из файла или []
    """
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        return json.load(f)

def _save_json(path: str, data: Any) -> None:
    """
    Сохранить данные в JSON-файл.
    :param path: Путь к файлу
    :param data: Данные для сохранения
    """
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)