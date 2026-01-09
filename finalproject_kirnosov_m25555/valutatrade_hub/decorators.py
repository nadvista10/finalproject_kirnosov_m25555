import functools
from inspect import signature
from valutatrade_hub.logging_config import logger  # импортируем наш логгер
from typing import Optional, Iterable

def log_action_simple(hidden_params: Optional[Iterable[str]] = None):
    """
    Логирует вызов функции с параметрами по именам и результат/исключение.
    Не выводит self и параметры из hidden_params.

    :param hidden_params: список имён параметров, которые не логируются
    """
    hidden_params = set(hidden_params or [])

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            sig = signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()

            # Превращаем в словарь и убираем self + скрытые параметры
            params = {
                k: v for k, v in bound_args.arguments.items()
                if k != "self" and k not in hidden_params
            }

            try:
                result = func(*args, **kwargs)
                logger.info(f"Функция '{func_name}' вызвана с {params}, результат=OK")
                return result
            except Exception as e:
                logger.info(f"Функция '{func_name}' вызвана с {params}, результат={type(e).__name__}")
                raise

        return wrapper
    return decorator