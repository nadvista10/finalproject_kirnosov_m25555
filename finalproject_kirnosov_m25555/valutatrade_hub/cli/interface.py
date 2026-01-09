import argparse
from datetime import datetime
import shlex
from typing import List, Optional
from valutatrade_hub.core.usecases import get_exchange_rates_full, register_user, login_user, get_user_portfolio, get_exchange_rates

# Глобальная переменная для хранения текущего пользователя
current_user = None

def handle_get_rate(args: List[str]) -> None:
    """
    Обработчик команды get-rate. Показывает курс одной валюты к другой.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="get-rate")
    parser.add_argument("get-rate")
    parser.add_argument("-f", "--from", dest='from_currency', required=True)
    parser.add_argument("-t", "--to", dest='to_currency', required=True)
    try:
        parsed = parser.parse_args(args)
        from_currency = parsed.from_currency.upper()
        to_currency = parsed.to_currency.upper()
        rates = get_exchange_rates_full()
        if from_currency not in rates or to_currency not in rates:
            print(f"Курс {from_currency}→{to_currency} недоступен. Повторите попытку позже.")
            return
        from_rate = rates.get(from_currency)
        to_rate = rates.get(to_currency)

        ratio = (from_rate["rate"] / to_rate["rate"])
        earlier = min(datetime.fromisoformat(to_rate["date"]), datetime.fromisoformat(from_rate["date"]))
        print(f"Курс {from_currency}→{to_currency}: {ratio:.8f} (обновлено {earlier.isoformat(sep=' ', timespec='seconds')})")
        print(f"Обратный курс {to_currency}→{from_currency}: {1/ratio:.8f}")

    except SystemExit:
        print("Ошибка: требуется указать --to и --from. Пример: get-rate --from USD --to EUR")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_login(args: List[str]) -> None:
    """
    Обработчик команды login. Выполняет аутентификацию пользователя и выводит результат.
    :param args: Аргументы командной строки
    """
    global current_user
    parser = argparse.ArgumentParser(prog="login")
    parser.add_argument("login")
    parser.add_argument("-u", "--username", required=True)
    parser.add_argument("-p", "--password", required=True)
    try:
        parsed = parser.parse_args(args)
        code, user = login_user(parsed.username, parsed.password)
        if code == 'ok':
            current_user = user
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
    parser.add_argument("-u", "--username", required=True)
    parser.add_argument("-p", "--password", required=True)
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

def handle_show_portfolio(args: List[str]) -> None:
    """
    Обработчик команды show-portfolio. Показывает портфель пользователя.
    :param args: Аргументы командной строки
    """
    global current_user
    parser = argparse.ArgumentParser(prog="show-portfolio")
    parser.add_argument("show-portfolio")
    parser.add_argument("-b", "--base", default="USD")
    try:
        parsed = parser.parse_args(args)
        if current_user is None:
            print("Сначала выполните login")
            return
        base = parsed.base.upper()
        from valutatrade_hub.core.usecases import get_exchange_rates
        rates = get_exchange_rates()
        if base not in rates:
            print(f"Неизвестная базовая валюта '{base}'")
            return
        portfolio = get_user_portfolio(current_user.user_id)
        if not portfolio or not portfolio.wallets:
            print("У пользователя нет кошельков.")
            return
        print(f"Портфель пользователя '{current_user.username}' (база: {base}):")
        for code, wallet in portfolio.wallets.items():
            # стоимость каждой валюты в base
            value_in_base = wallet.balance * (rates.get(code, 1.0) / rates[base])
            print(f"- {code}: {wallet.balance:.4f}  → {value_in_base:.2f} {base}")
        print("-" * 33)
        total = portfolio.get_total_value(base)
        print(f"ИТОГО: {total:,.2f} {base}")
    except SystemExit:
        print("Ошибка: требуется указать правильные аргументы. Пример: show-portfolio --base USD")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_buy(args: List[str]) -> None:
    """
    Обработчик команды buy. Покупка валюты в портфель пользователя.
    :param args: Аргументы командной строки
    """
    global current_user
    parser = argparse.ArgumentParser(prog="buy")
    parser.add_argument("buy")
    parser.add_argument("-c", "--currency", required=True)
    parser.add_argument("-a", "--amount", required=True, type=float)
    try:
        parsed = parser.parse_args(args)
        if current_user is None:
            print("Сначала выполните login")
            return
        currency = parsed.currency.upper()
        amount = parsed.amount
        from valutatrade_hub.core.usecases import buy_currency
        code, details = buy_currency(current_user.user_id, currency, amount)
        if code == "bad_amount":
            print("'amount' должен быть положительным числом")
            return
        if code == "no_rate":
            print(f"Не удалось получить курс для {currency}")
            return
        if code == "ok":
            print(f"Покупка выполнена: {details['amount']:.4f} {details['currency']} по курсу {details['rate']:,.2f} USD/{details['currency']}")
            print(f"Изменения в портфеле:")
            print(f"- {details['currency']}: было {details['before']:.4f} → стало {details['after']:.4f}")
            print(f"Оценочная стоимость покупки: {details['cost']:,.2f} USD")
    except SystemExit:
        print("Ошибка: требуется указать --currency и --amount. Пример: buy --currency BTC --amount 0.05")
    except Exception as e:
        print(f"Ошибка: {e}")
        #traceback.print_exc()

def handle_sell(args: List[str]) -> None:
    """
    Обработчик команды sell. Продажа валюты из портфеля пользователя.
    :param args: Аргументы командной строки
    """
    global current_user
    parser = argparse.ArgumentParser(prog="sell")
    parser.add_argument("sell")
    parser.add_argument("-c", "--currency", required=True)
    parser.add_argument("-a", "--amount", required=True, type=float)
    try:
        parsed = parser.parse_args(args)
        if current_user is None:
            print("Сначала выполните login")
            return
        currency = parsed.currency.upper()
        amount = parsed.amount
        from valutatrade_hub.core.usecases import sell_currency
        code, details = sell_currency(current_user.user_id, currency, amount)
        if code == "bad_amount":
            print("'amount' должен быть положительным числом")
            return
        if code == "no_rate":
            print(f"Не удалось получить курс для {currency}")
            return
        if code == "no_portfolio":
            print("Портфель пользователя не найден.")
            return
        if code == "no_wallet":
            print(f"Кошелёк для {currency} не найден.")
            return
        if code == "insufficient_funds":
            print("Недостаточно средств на кошельке.")
            return
        if code == "ok":
            print(f"Продажа выполнена: {details['amount']:.4f} {details['currency']} по курсу {details['rate']:,.2f} USD/{details['currency']}")
            print(f"Изменения в портфеле:")
            print(f"- {details['currency']}: было {details['before']:.4f} → стало {details['after']:.4f}")
            print(f"Оценочная выручка: {details['proceeds']:,.2f} USD")
            if details['usd_before'] is not None:
                print(f"USD: было {details['usd_before']:.2f} → стало {details['usd_after']:.2f}")
    except SystemExit:
        print("Ошибка: требуется указать --currency и --amount. Пример: sell --currency BTC --amount 0.01")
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
    if cmd == "show-portfolio":
        handle_show_portfolio([cmd] + args)
        return True
    if cmd == "buy":
        handle_buy([cmd] + args)
        return True
    if cmd == "sell":
        handle_sell([cmd] + args)
        return True
    if cmd == "get-rate":
        handle_get_rate([cmd] + args)
        return True
    return False

def main() -> None:
    """
    Точка входа в CLI-приложение. Запускает интерактивный цикл команд.
    """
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
            print("Доступные команды:" \
            "\n  register --username <имя> --password <пароль>" \
            "\n  login --username <имя> --password <пароль>" \
            "\n  show-portfolio [--base <валюта>]" \
            "\n  buy --currency <валюта> --amount <число>" \
            "\n  sell --currency <валюта> --amount <число>")
            continue
        try:
            args = shlex.split(command)
            cmd = args[0]
            if not command_router(cmd, args[1:]):
                print("Неизвестная команда. help для справки.")
        except Exception as e:
            print(f"Ошибка: {e}")
