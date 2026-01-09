import json
import os
import random
import string
from datetime import datetime
from typing import Any, Dict, Optional, Tuple
from valutatrade_hub.core.utils import hash_password
from valutatrade_hub.core.models import User, Portfolio, Wallet


DATA_DIR = os.path.join(os.path.dirname(__file__), '../../data')
USERS_PATH = os.path.join(DATA_DIR, 'users.json')
PORTFOLIOS_PATH = os.path.join(DATA_DIR, 'portfolios.json')
RATES_PATH = os.path.join(DATA_DIR, 'rates.json')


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

_data_cache: Dict[str, Any] = {
    'users': None,
    'portfolios': None,
    'rates': None
}

def load_data(kind: str) -> Any:
    """
    Получить данные (users, portfolios, rates) из кэша или файла.
    :param kind: Тип данных ('users', 'portfolios', 'rates')
    :return: Список объектов или данные
    """
    if kind not in _data_cache:
        raise ValueError(f"Unknown data kind: {kind}")
    if _data_cache[kind] is not None:
        return _data_cache[kind]
    if kind == 'users':
        data = _load_json(USERS_PATH)
        result = [_deserialize_user(u) for u in data]
    elif kind == 'portfolios':
        data = _load_json(PORTFOLIOS_PATH)
        result = [_deserialize_portfolio(p) for p in data]
    elif kind == 'rates':
        data = _load_json(RATES_PATH)
        result = data
    _data_cache[kind] = result
    return result

def update_data(kind: str, new_data: Optional[Any] = None) -> None:
    """
    Обновить кэш и сохранить данные в json для kind ('users', 'portfolios', 'rates').
    :param kind: Тип ('users', 'portfolios', 'rates')
    :param new_data: Новые данные для сохранения и кэширования
    """
    if kind not in _data_cache:
        raise ValueError(f"Unknown data kind: {kind}")
    _data_cache[kind] = new_data
    if new_data is not None:
        if kind == 'users':
            _save_json(USERS_PATH, [_serialize_user(u) for u in new_data])
        elif kind == 'portfolios':
            _save_json(PORTFOLIOS_PATH, [_serialize_portfolio(p) for p in new_data])
        elif kind == 'rates':
            _save_json(RATES_PATH, new_data)

def _update_currency_rate(code: str) -> tuple:
    """
    Заглушка: возвращает курс 0 и текущую дату для указанной валюты.
    :param code: Код валюты (например, 'USD')
    :return: (курс, дата)
    """
    code = code.upper().strip()
    rate = load_data('rates')[code]["rate"]
    return {"rate": rate , "date": datetime.now().isoformat(sep=" ", timespec="seconds")}

def _save_json(path: str, data: Any) -> None:
    """
    Сохранить данные в JSON-файл.
    :param path: Путь к файлу
    :param data: Данные для сохранения
    """
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _deserialize_user(data: dict) -> User:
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

def _serialize_user(user: User) -> dict:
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

def _deserialize_wallet(data: dict, code:str) -> Wallet:
    """
    Десериализовать кошелёк из словаря.
    :param data: dict
    :return: Wallet
    """
    return Wallet(
        currency_code=code,
        balance=data.get('balance', 0.0)
    )

def _serialize_wallet(wallet: Wallet) -> dict:
    """
    Сериализовать кошелёк в словарь.
    :param wallet: Wallet
    :return: dict
    """
    return {
        'balance': wallet.balance
    }

def _deserialize_portfolio(data: dict) -> Portfolio:
    """
    Десериализовать портфель из словаря.
    :param data: dict
    :return: Portfolio
    """
    wallets = {code: _deserialize_wallet(w, code) for code, w in data.get('wallets', {}).items()}
    return Portfolio(
        user_id=data['user_id'],
        wallets=wallets
    )

def _serialize_portfolio(portfolio: Portfolio) -> dict:
    """
    Сериализовать портфель в словарь.
    :param portfolio: Portfolio
    :return: dict
    """
    return {
        'user_id': portfolio.user_id,
        'wallets': {code: _serialize_wallet(w) for code, w in portfolio.wallets.items()}
    }

def _generate_salt(length: int = 8) -> str:
    """
    Сгенерировать случайную строку-соль.
    :param length: Длина соли
    :return: Строка
    """
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def register_user(username: str, password: str) -> Tuple[str, Optional[User]]:
    """
    Зарегистрировать нового пользователя.
    :param username: Имя пользователя
    :param password: Пароль
    :return: (код результата, User или None)
    """
    users = load_data('users')
    if any(u.username == username for u in users):
        return 'user_exists', None
    if len(password) < 4:
        return 'short_password', None
    user_id = max([u.user_id for u in users], default=0) + 1
    salt = _generate_salt()
    hashed = hash_password(password, salt)
    user = User(user_id, username, salt, datetime.now(), hashed)
    users.append(user)
    update_data('users', users)
    portfolios = load_data('portfolios')
    portfolios.append(Portfolio(user_id, {}))
    update_data('portfolios', portfolios)
    return 'ok', user

def login_user(username: str, password: str) -> Tuple[str, Optional[User]]:
    """
    Аутентифицировать пользователя.
    :param username: Имя пользователя
    :param password: Пароль
    :return: (код результата, User или None)
    """
    users = load_data('users')
    user = next((u for u in users if u.username == username), None)
    if not user:
        return 'not_found', None
    if not user.verify_password(password):
        return 'bad_password', None
    return 'ok', user

def get_exchange_rates_full(max_age_sec: int = 300) -> dict:
    """
    Получить словарь курсов валют из rates.json или кэша.
    :return: Словарь курсов
    """
    rates = load_data('rates')
    if not isinstance(rates, dict):
        raise ValueError("Некорректный формат файла rates.json")
    
    now = datetime.now()
    for code, val in list(rates.items()):
        if isinstance(val, dict) and "date" in val:
            try:
                dt = datetime.fromisoformat(val["date"])
                if (now - dt).total_seconds() > max_age_sec:
                    rates[code] = _update_currency_rate(code)
            except Exception:
                rates[code] = _update_currency_rate(code)
        else:
            rates[code] = _update_currency_rate(code)
    update_data('rates', rates)
    return rates

def get_exchange_rates(max_age_sec: int = 300) -> dict:
    """
    Получить словарь курсов валют из rates.json или кэша.
    :return: Словарь курсов
    """
    full_rates = get_exchange_rates_full(max_age_sec)
    transformed_rates = {code: val["rate"] for code, val in full_rates.items()}
    return transformed_rates

def get_user_portfolio(user_id: int) -> Optional[Portfolio]:
    """
    Получить портфель пользователя по user_id.
    :param user_id: ID пользователя
    :return: Portfolio или None
    """
    portfolios = load_data('portfolios')
    for p in portfolios:
        if p.user_id == user_id:
            return p
    return None

def _get_or_create_portfolio(user_id: int, portfolios: list) -> Portfolio:
    """
    Получить портфель пользователя из списка или создать новый, если не найден.
    :param user_id: ID пользователя
    :param portfolios: Список портфелей
    :return: Portfolio
    """
    for p in portfolios:
        if p.user_id == user_id:
            return p
    portfolio = Portfolio(user_id, {})
    portfolios.append(portfolio)
    return portfolio

def _get_or_create_wallet(portfolio: Portfolio, currency: str) -> Wallet:
    """
    Получить кошелёк по валюте или создать новый, если не найден.
    """
    try:
        return portfolio.get_wallet(currency)
    except KeyError:
        portfolio.add_currency(currency)
        return portfolio.get_wallet(currency)

def _get_rates(currency: str) -> tuple:
    """
    Получить курсы валют и проверить наличие валюты.
    """
    rates = get_exchange_rates()
    if currency not in rates:
        return None, None
    return rates, rates[currency]

def buy_currency(user_id: int, currency: str, amount: float) -> tuple:
    """
    Купить валюту для пользователя. Возвращает (код, детали) — код результата и dict с деталями (или None).
    :param user_id: ID пользователя
    :param currency: Код валюты
    :param amount: Количество валюты
    :return: (код, детали или None)
    """
    if amount <= 0:
        return ("bad_amount", None)
    rates, rate = _get_rates(currency)
    if not rates:
        return ("no_rate", None)
    portfolios = load_data('portfolios')
    portfolio = _get_or_create_portfolio(user_id, portfolios)
    wallet = _get_or_create_wallet(portfolio, currency)
    before = wallet.balance
    wallet.deposit(amount)
    update_data('portfolios', portfolios)
    return ("ok", {
        "currency": currency,
        "amount": amount,
        "rate": rate,
        "before": before,
        "after": wallet.balance,
        "cost": amount * rate
    })

def sell_currency(user_id: int, currency: str, amount: float) -> tuple:
    """
    Продать валюту пользователя. Возвращает (код, детали) — код результата и dict с деталями (или None).
    :param user_id: ID пользователя
    :param currency: Код валюты
    :param amount: Количество валюты
    :return: (код, детали или None)
    """
    if amount <= 0:
        return ("bad_amount", None)
    rates, rate = _get_rates(currency)
    if not rates:
        return ("no_rate", None)
    portfolios = load_data('portfolios')
    portfolio = _get_or_create_portfolio(user_id, portfolios)
    try:
        wallet = portfolio.get_wallet(currency)
    except KeyError:
        return ("no_wallet", None)
    before = wallet.balance
    if amount > wallet.balance:
        return ("insufficient_funds", None)
    wallet.withdraw(amount)
    proceeds = amount * rate
    usd_before = usd_after = None
    if currency != "USD":
        usd_wallet = _get_or_create_wallet(portfolio, "USD")
        usd_before = usd_wallet.balance
        usd_wallet.deposit(proceeds)
        usd_after = usd_wallet.balance
    update_data('portfolios', portfolios)
    return ("ok", {
        "currency": currency,
        "amount": amount,
        "rate": rate,
        "before": before,
        "after": wallet.balance,
        "proceeds": proceeds,
        "usd_before": usd_before,
        "usd_after": usd_after
    })