import hashlib
from datetime import datetime
from typing import Dict

class User:
    def __init__(self, user_id: int, username: str, password: str, salt: str, registration_date: datetime):
        self._user_id: int = user_id
        self._salt: str = salt
        self._registration_date: datetime = registration_date
        self.username = username  # setter с валидацией
        self.change_password(password)  # хеширует и сохраняет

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