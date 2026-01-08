import argparse
import shlex
from typing import List
from valutatrade_hub.core.usecases import register_user, login_user

def handle_login(args: List[str]) -> None:
    """
    Обработчик команды login. Выполняет аутентификацию пользователя и выводит результат.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="login")
    parser.add_argument("login")
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    try:
        parsed = parser.parse_args(args)
        code, user = login_user(parsed.username, parsed.password)
        if code == 'ok':
            print(f"Вы вошли как '{user.username}' (ID: {user.user_id})")
        elif code == 'not_found':
            print(f"Пользователь '{parsed.username}' не найден")
        elif code == 'bad_password':
            print("Неверный пароль")
        else:
            print("Ошибка входа")
    except SystemExit:
        print("Ошибка: требуется указать --username и --password. Пример: login --username alice --password 1234")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_register(args: List[str]) -> None:
    """
    Обработчик команды register. Регистрирует нового пользователя и выводит результат.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="register")
    parser.add_argument("register")
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    try:
        parsed = parser.parse_args(args)
        code, user = register_user(parsed.username, parsed.password)
        if code == 'ok':
            print(f"Пользователь '{user.username}' зарегистрирован (id={user.user_id}). Войдите: login --username {user.username} --password ****")
        elif code == 'user_exists':
            print(f"Имя пользователя '{parsed.username}' уже занято")
        elif code == 'short_password':
            print("Пароль должен быть не короче 4 символов")
        else:
            print("Ошибка регистрации")
    except SystemExit:
        print("Ошибка: требуется указать --username и --password. Пример: register --username alice --password 1234")
    except Exception as e:
        print(f"Ошибка: {e}")

def command_router(cmd: str, args: List[str]) -> bool:
    """
    Роутер команд CLI. Вызывает соответствующий обработчик.
    :param cmd: Имя команды
    :param args: Аргументы команды
    :return: True если команда распознана, иначе False
    """
    if cmd == "register":
        handle_register([cmd] + args)
        return True
    if cmd == "login":
        handle_login([cmd] + args)
        return True
    return False

def main() -> None:
    """
    Точка входа в CLI-приложение. Запускает интерактивный цикл команд.
    """
    print("Валютный кошелек CLI. Введите команду (help для справки, exit для выхода):")
    while True:
        try:
            command = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            break
        if not command:
            continue
        if command in ("exit", "quit"):
            print("Выход.")
            break
        if command == "help":
            print("Доступные команды:\n  register --username <имя> --password <пароль>\n  login --username <имя> --password <пароль>")
            continue
        try:
            args = shlex.split(command)
            cmd = args[0]
            if not command_router(cmd, args[1:]):
                print("Неизвестная команда. help для справки.")
        except Exception as e:
            print(f"Ошибка: {e}")
