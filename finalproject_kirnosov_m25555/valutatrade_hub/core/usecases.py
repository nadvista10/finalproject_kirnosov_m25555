import random
import string
from datetime import datetime
from typing import Optional
from valutatrade_hub.parser_service.api_clients import CoinGeckoClient, ExchangeRateApiClient
from valutatrade_hub.core.currencies import get_currency
from valutatrade_hub.core.exceptions import CurrencyRateNotFoundError, UnauthorizedUserAccessError, UserAlreadyExistsError, UserBadPasswordError, UserNotFoundError
from valutatrade_hub.core.models import User, Portfolio, Wallet
from valutatrade_hub.decorators import log_action_simple
from valutatrade_hub.infra.database import load_from_file, save_to_file
from valutatrade_hub.infra.settings import SettingsLoader
from valutatrade_hub.parser_service.config import ParserConfig

class UsersManager:
    _dataPath : str = None
    _instance = None
    _cache: list[User] | None = None
    _loginned_user : User = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._dataPath is None:
            self._dataPath = SettingsLoader().get("users_path", ParserConfig.USERS_FILE_PATH)
        if self._cache is None:
            self._cache = self._load_users()

    def _load_users(self) -> list[User]:
        user_data = load_from_file(self._dataPath)
        result = [self._deserialize_user(u) for u in user_data]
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
        save_to_file(self._dataPath, [self._serialize_user(u) for u in self._cache])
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
    _historyPath : str = None
    _instance = None
    _cache : dict[str, dict] = None
    _history_cache : dict[str, dict] = None
    _ttl_seconds : int = None

    _coingecko_client = CoinGeckoClient()
    _exchange_client = ExchangeRateApiClient()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._dataPath is None:
            self._dataPath = SettingsLoader().get("rates_path", ParserConfig.RATES_FILE_PATH)
        if self._historyPath is None:
            self._historyPath = SettingsLoader().get("exchange_rates_path", ParserConfig.HISTORY_FILE_PATH)
        if self._cache is None:
            self._cache = self._load_rates()
        if self._history_cache is None:
            self._history_cache = self._load_rates_history()
        if self._ttl_seconds is None:
            self._ttl_seconds = SettingsLoader().get("rates_ttl_seconds", 300)

    def _load_rates(self) -> dict[str, dict]:
        data = load_from_file(self._dataPath)
        return data
    
    def _load_rates_history(self) -> dict[str, dict]:
        data = load_from_file(self._historyPath)
        return data

    def get_exchange_rates_full(self) -> dict:
        now = datetime.now()
        if not self._cache or "last_refresh" not in self._cache or "pairs" not in self._cache:
            self._update_currency_rate()
        else:
            last_refresh_str = self._cache["last_refresh"]
            last_refresh_dt = datetime.fromisoformat(last_refresh_str)
            if (now - last_refresh_dt).total_seconds() > self._ttl_seconds:
                self._update_currency_rate()
        return self._transform_format(self._cache)
    
    def update_pairs(self, update_gecko = True, update_exchange = True) -> None:
        self._update_currency_rate(update_gecko, update_exchange)

    def _transform_format(self, new_format):
        return new_format["pairs"]

    def _update_currency_rate(self, update_gecko = True, update_exchange = True) -> dict[str, str | float]:
        if "pairs" not in self._cache:
            self._cache["pairs"] = {}
        if update_gecko:
            gecko = self._coingecko_client.fetch_rates()
            for cur, info in gecko.items():
                self._cache["pairs"][cur] = info
                self._update_history(cur, info)

        if update_exchange:
            exchange = self._exchange_client.fetch_rates()
            for cur, info in exchange.items():
                self._cache["pairs"][cur] = info
                self._update_history(cur, info)
        self._cache["last_refresh"] = datetime.now().isoformat()
        save_to_file(self._dataPath, self._cache)

    def _update_history(self, currency, data) -> None:
        if currency not in self._history_cache:
            self._history_cache[currency] = []
        old_date = data['updated_at']
        dt = datetime.strptime(old_date, "%Y-%m-%d %H:%M:%S")
        new_date = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        self._history_cache[currency].append({
            "id": f"{currency}_USD_{new_date}",
            "from_currency": currency,
            "to_currency": "USD",
            "rate": data["rate"],
            "timestamp": new_date,
            "source": data["source"]
        })
        save_to_file(self._historyPath, self._history_cache)

    def get_rate(self, from_code: str, to_code: str) -> tuple[float, datetime]:
        from_data = get_currency(from_code)
        to_data = get_currency(to_code)
        rates = self.get_exchange_rates_full()

        if from_code not in rates:
            raise CurrencyRateNotFoundError(from_code)
        if to_code not in rates:
            raise CurrencyRateNotFoundError(to_code)
        
        from_rate = rates[from_code]
        to_rate = rates[to_code]
        ratio = (from_rate["rate"] / to_rate["rate"])
        earlier = min(datetime.fromisoformat(to_rate["updated_at"]), datetime.fromisoformat(from_rate["updated_at"]))
        return ratio, earlier

class PortfoliosManager:
    _dataPath : str = None
    _instance = None
    _cache : list[Portfolio] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._dataPath is None:
            self._dataPath = SettingsLoader().get("portfolios_path", ParserConfig.PORTFOLIOS_FILE_PATH)
        if self._cache is None:
            self._cache = self._load_portfolio()
    
    def _load_portfolio(self) -> list[Portfolio]:
        data = load_from_file(self._dataPath)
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
        save_to_file(self._dataPath, [self._serialize_portfolio(p) for p in self._cache])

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
        local_user = UsersManager().get_loginned_user()
        if local_user is None or local_user.user_id != user_id:
            raise UnauthorizedUserAccessError(user_id)
        
        if amount <= 0:
            raise ValueError("Количество должно быть положительным")
        
        currency_info = get_currency(currency)

        rates = RatesManager().get_exchange_rates_full()
        if not currency in rates:
            raise CurrencyRateNotFoundError(currency)
        rate = rates[currency]["rate"]
        
        wallet = self._get_or_create_wallet(user_id, currency)

        before = wallet.balance
        wallet.deposit(amount)

        save_to_file(self._dataPath, [self._serialize_portfolio(p) for p in self._cache])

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
        local_user = UsersManager().get_loginned_user()
        if local_user is None or local_user.user_id != user_id:
            raise UnauthorizedUserAccessError(user_id)
        
        if amount <= 0:
            raise ValueError("Количество должно быть положительным")
        
        currency_info = get_currency(currency)

        rates = RatesManager().get_exchange_rates_full()
        if not currency in rates:
            raise CurrencyRateNotFoundError(currency)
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

        save_to_file(self._dataPath, [self._serialize_portfolio(p) for p in self._cache])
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