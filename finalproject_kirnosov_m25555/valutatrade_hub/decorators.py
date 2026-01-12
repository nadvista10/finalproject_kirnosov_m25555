import functools
from inspect import signature
from valutatrade_hub.logging_config import logger
from typing import Optional, Iterable


def log_action_simple(hidden_params: Optional[Iterable[str]] = None):
    hidden_params = set(hidden_params or [])

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            sig = signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()

            params = {
                k: v
                for k, v in bound_args.arguments.items()
                if k != "self" and k not in hidden_params
            }

            try:
                result = func(*args, **kwargs)
                logger.info(f"Функция '{func_name}' вызвана с {params}, результат=OK")
                return result
            except Exception as e:
                logger.info(
                    f"Функция '{func_name}' вызвана с {params}, результат={type(e).__name__}"
                )
                raise

        return wrapper

    return decorator
