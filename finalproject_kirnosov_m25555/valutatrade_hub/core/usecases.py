import json
import os
import random
import string
from datetime import datetime
from valutatrade_hub.core.models import User, Portfolio, Wallet

DATA_DIR = os.path.join(os.path.dirname(__file__), '../../data')
USERS_PATH = os.path.join(DATA_DIR, 'users.json')
PORTFOLIOS_PATH = os.path.join(DATA_DIR, 'portfolios.json')


def _load_json(path):
	if not os.path.exists(path):
		return []
	with open(path, encoding='utf-8') as f:
		return json.load(f)
	
def _save_json(path, data):
	with open(path, 'w', encoding='utf-8') as f:
		json.dump(data, f, ensure_ascii=False, indent=2)

def _deserialize_user(data: dict) -> User:
	return User(
		user_id=data['user_id'],
		username=data['username'],
		password=None,
		salt=data['salt'],
		registration_date=datetime.fromisoformat(data['registration_date']),
		hashed_password=data['hashed_password']
	)

def _serialize_user(user: User) -> dict:
	return {
		'user_id': user.user_id,
		'username': user.username,
		'hashed_password': user.hashed_password,
		'salt': user.salt,
		'registration_date': user.registration_date.isoformat()
	}

def _deserialize_wallet(data: dict) -> Wallet:
	return Wallet(
		currency_code=data['currency_code'],
		balance=data.get('balance', 0.0)
	)

def _serialize_wallet(wallet: Wallet) -> dict:
	return {
		'currency_code': wallet.currency_code,
		'balance': wallet.balance
	}

def _deserialize_portfolio(data: dict) -> Portfolio:
	wallets = {code: _deserialize_wallet(w) for code, w in data.get('wallets', {}).items()}
	return Portfolio(
		user_id=data['user_id'],
		wallets=wallets
	)

def _serialize_portfolio(portfolio: Portfolio) -> dict:
	return {
		'user_id': portfolio.user_id,
		'wallets': {code: _serialize_wallet(w) for code, w in portfolio.wallets.items()}
	}

def _generate_salt(length: int = 8) -> str:
	return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def register_user(username: str, password: str) -> str:
	users_data = _load_json(USERS_PATH)
	users = [_deserialize_user(u) for u in users_data]
	
	if any(u.username == username for u in users):
		return f"Имя пользователя '{username}' уже занято"
	if len(password) < 4:
		return "Пароль должен быть не короче 4 символов"
	
	user_id = max([u.user_id for u in users], default=0) + 1
	salt = _generate_salt()
	
	user = User(user_id, username, password, salt, datetime.now())
	users.append(user)
	
	_save_json(USERS_PATH, [_serialize_user(u) for u in users])
	
	portfolios_data = _load_json(PORTFOLIOS_PATH)
	portfolios = [_deserialize_portfolio(p) for p in portfolios_data]
	portfolios.append(Portfolio(user_id, {}))
	_save_json(PORTFOLIOS_PATH, [_serialize_portfolio(p) for p in portfolios])
	return f"Пользователь '{username}' зарегистрирован (id={user.user_id}). Войдите: login --username {username} --password ****"
