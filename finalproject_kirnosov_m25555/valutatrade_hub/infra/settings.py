import os
import toml
from typing import Any


class SettingsLoader:
    _instance = None
    _config = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_config", None) is None:
            self._load_config()

    def _load_config(self):
        pyproject_path = os.path.join(os.path.dirname(__file__), "../../pyproject.toml")
        data = toml.load(pyproject_path)
        self._config = data.get("tool", {}).get("valutatrade", {})

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)
