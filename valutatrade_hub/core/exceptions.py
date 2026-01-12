class InsufficientFundsError(Exception):
    def __init__(self, available, required, code):
        super().__init__(
            f"Недостаточно средств: доступно {available} {code}, требуется {required} {code}"
        )


class CurrencyNotFoundError(Exception):
    def __init__(self, code):
        super().__init__(f"Неизвестная валюта '{code}'")


class ApiRequestError(Exception):
    def __init__(self, reason):
        super().__init__(f"Ошибка при обращении к внешнему API: {reason}")


class UserAlreadyExistsError(Exception):
    def __init__(self, username):
        super().__init__(f"Пользователь с именем '{username}' уже существует")


class UserNotFoundError(Exception):
    def __init__(self, username):
        super().__init__(f"Пользователь с именем '{username}' не найден")


class UserBadPasswordError(Exception):
    def __init__(self):
        super().__init__("Неверный пароль пользователя")


class UserBadUsernameError(Exception):
    def __init__(self):
        super().__init__("Ошибка валидации имени пользователя")


class WalletNotFoundError(Exception):
    def __init__(self, currency):
        super().__init__(f"Кошелек с валютой '{currency}' не найден")


class UnauthorizedUserAccessError(Exception):
    def __init__(self, userId):
        super().__init__(f"Доступ к информации пользователя с ID '{userId}' запрещён")


class CurrencyRateNotFoundError(Exception):
    def __init__(self, currency):
        super().__init__(f"Курс для валюты '{currency}' не найден")
