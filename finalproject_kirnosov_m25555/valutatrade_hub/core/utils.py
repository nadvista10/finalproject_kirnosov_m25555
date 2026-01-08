# Хеширование пароля с солью (sha256)
import hashlib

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
