import json
import os
from typing import Any

class DatabaseManager:
    _instance : DatabaseManager = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        pass
    def load_from_file(self, path: str) -> Any:
        """
        Загрузить данные из JSON-файла по указанному пути.
        :param path: Путь к файлу
        :return: Данные из файла или []
        """
        if not os.path.exists(path):
            return []
        with open(path, encoding='utf-8') as f:
            return json.load(f)

    def save_to_file(self, path: str, data: Any) -> None:
        """
        Сохранить данные в JSON-файл.
        :param path: Путь к файлу
        :param data: Данные для сохранения
        """
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def load_from_file(path: str) -> Any:
    DatabaseManager().load_from_file(path)

def save_to_file(path: str, data: Any) -> None:
    DatabaseManager().save_to_file(path, data)