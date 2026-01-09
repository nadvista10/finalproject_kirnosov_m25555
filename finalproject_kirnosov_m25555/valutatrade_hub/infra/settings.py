import json
import os
import toml
from typing import Any, Dict

class SettingsLoader:
    """
    Singleton для загрузки и хранения конфигурации проекта.
    Реализован через __new__ (просто и понятно, не требует метакласса).
    """
    _instance = None
    _config = None


    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, '_config', None) is None:
            self._load_config()

    def _load_config(self):
        pyproject_path = os.path.join(os.path.dirname(__file__), '../../pyproject.toml')
        data = toml.load(pyproject_path)
        self._config = data.get('tool', {}).get('valutatrade', {})

    def get(self, key: str, default: Any = None) -> Any:
        """
        Получить значение настройки по ключу.
        :param key: Ключ настройки
        :param default: Значение по умолчанию, если ключ не найден
        :return: Значение настройки или default
        """
        return self._config.get(key, default)