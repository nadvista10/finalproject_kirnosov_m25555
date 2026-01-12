import argparse
import shlex
from typing import List
from valutatrade_hub.parser_service.api_clients import ExchangeRateApiClient
from valutatrade_hub.parser_service.config import ParserConfig
from valutatrade_hub.core.exceptions import CurrencyNotFoundError, CurrencyRateNotFoundError, InsufficientFundsError, UserAlreadyExistsError, UserBadPasswordError, UserBadUsernameError, UserNotFoundError, WalletNotFoundError
from valutatrade_hub.core.usecases import PortfoliosManager, RatesManager, UsersManager

def handle_show_rates(args: List[str]) -> None:
    """
    Обработчик команды show-rates. Показывает список актуальных курсов из локального кеша с фильтрацией.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="show-rates")
    parser.add_argument("show-rates")
    parser.add_argument("--currency", type=str, nargs="*", required=False, help="Коды валют через пробел или несколько раз")
    parser.add_argument("--top", type=int, required=False)
    parser.add_argument("--base", type=str, required=False, default="USD")

    try:
        parsed = parser.parse_args(args)
        base = parsed.base.upper() if parsed.base else "USD"
        errors = []
        results = []
        updated_ats = []
        rm = RatesManager()

        # Получаем список валют для обработки
        if parsed.currency and len(parsed.currency) > 0:
            codes = [c.upper() for c in parsed.currency]
        else:
            codes = list(ParserConfig.CRYPTO_CURRENCIES.keys()) + list(ParserConfig.FIAT_CURRENCIES.keys())
            codes = [c.upper() for c in codes if c.upper() != base]

        for code in codes:
            try:
                value, dt = rm.get_rate(code, base)
                results.append((f"{code}_{base}", value, dt))
                updated_ats.append(dt)
            except CurrencyRateNotFoundError as e:
                errors.append(f"{code}: {str(e)}")
            except Exception as e:
                errors.append(f"{code}: {str(e)}")

        # топ
        if parsed.top:
            results = sorted(results, key=lambda x: x[1], reverse=True)[:parsed.top]
            updated_ats = [r[2] for r in results]

        # Самое раннее время обновления
        updated_at_fmt = "N/A"
        if updated_ats:
            min_time = min(updated_ats)
            updated_at_fmt = min_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        print(f"Rates from cache (updated at {updated_at_fmt}):")
        for name, value, _ in results:
            print(f"- {name}: {value:,.5f}")
        if errors:
            print("Ошибки:")
            for err in errors:
                print(f"  {err}")
    except SystemExit:
        print("Ошибка: требуется указать правильные аргументы. Пример: show-rates [--currency BTC] [--top 2] [--base EUR]")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_show_rates(args: List[str]) -> None:
    """
    Обработчик команды show-rates. Показывает список актуальных курсов из локального кеша с фильтрацией.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="show-rates")
    parser.add_argument("show-rates")
    parser.add_argument("--currency", type=str, nargs="*", required=False, help="Коды валют через пробел или несколько раз")
    parser.add_argument("--top", type=int, required=False)
    parser.add_argument("--base", type=str, required=False, default="USD")

    try:
        parsed = parser.parse_args(args)
        base = parsed.base.upper() if parsed.base else "USD"
        errors = []
        results = []
        updated_ats = []
        rm = RatesManager()

        # Получаем список валют для обработки
        if parsed.currency and len(parsed.currency) > 0:
            codes = [c.upper() for c in parsed.currency]
        else:
            codes = list(ParserConfig.CRYPTO_CURRENCIES.keys()) + list(ParserConfig.FIAT_CURRENCIES.keys())
            codes = [c.upper() for c in codes if c.upper() != base]

        for code in codes:
            try:
                value, dt = rm.get_rate(code, base)
                results.append((f"{code}_{base}", value, dt))
                updated_ats.append(dt)
            except CurrencyRateNotFoundError as e:
                errors.append(f"{code}: {str(e)}")
            except Exception as e:
                errors.append(f"{code}: {str(e)}")

        # top N
        if parsed.top:
            if parsed.top <= 0:
                print("Ошибка: параметр --top должен быть положительным числом.")
                return
            results = sorted(results, key=lambda x: x[1], reverse=True)[:parsed.top]
            updated_ats = [r[2] for r in results]

        # Самое раннее время обновления
        updated_at_fmt = "N/A"
        if updated_ats:
            min_time = min(updated_ats)
            updated_at_fmt = min_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        print(f"Rates from cache (updated at {updated_at_fmt}):")
        for name, value, _ in results:
            print(f"- {name}: {value:,.5f}")
        if errors:
            print("Ошибки:")
            for err in errors:
                print(f"  {err}")
    except SystemExit:
        print("Ошибка: требуется указать правильные аргументы. Пример: show-rates [--currency BTC] [--top 2] [--base EUR]")
    except Exception as e:
        print(f"Ошибка: {e}")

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

        ratio, earlier = RatesManager().get_rate(from_currency, to_currency)

        print(f"Курс {from_currency}→{to_currency}: {ratio:.8f} (обновлено {earlier.isoformat(sep=' ', timespec='seconds')})")
        print(f"Обратный курс {to_currency}→{from_currency}: {1/ratio:.8f}")

    except SystemExit:
        print("Ошибка: требуется указать --to и --from. Пример: get-rate --from USD --to EUR")
    except CurrencyNotFoundError:
        print(f"Курс {from_currency}→{to_currency} недоступен. Повторите попытку позже.")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_login(args: List[str]) -> None:
    """
    Обработчик команды login. Выполняет аутентификацию пользователя и выводит результат.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="login")
    parser.add_argument("login")
    parser.add_argument("-u", "--username", required=True)
    parser.add_argument("-p", "--password", required=True)

    try:
        parsed = parser.parse_args(args)

        user = UsersManager().login_user(parsed.username, parsed.password)
        print(f"Вы вошли как '{user.username}' (ID: {user.user_id})")
    except SystemExit:
        print("Ошибка: требуется указать --username и --password. Пример: login --username alice --password 1234")
    except UserNotFoundError:
        print(f"Пользователь '{parsed.username}' не найден")
    except UserBadPasswordError:
        print("Неверный пароль")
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

        user = UsersManager().register_user(parsed.username, parsed.password)
        print(f"Пользователь '{user.username}' зарегистрирован (id={user.user_id}). Войдите: login --username {user.username} --password ****")
    except SystemExit:
        print("Ошибка: требуется указать --username и --password. Пример: register --username alice --password 1234")
    except UserAlreadyExistsError:
        print(f"Имя пользователя '{parsed.username}' уже занято")
    except UserBadPasswordError:
        print("Пароль должен быть не короче 4 символов")
    except UserBadUsernameError:
        print("Некорректное имя пользователя")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_show_portfolio(args: List[str]) -> None:
    """
    Обработчик команды show-portfolio. Показывает портфель пользователя.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="show-portfolio")
    parser.add_argument("show-portfolio")
    parser.add_argument("-b", "--base", default="USD")

    try:
        parsed = parser.parse_args(args)
        loginned_user = UsersManager().get_loginned_user()
        if loginned_user is None:
            print("Сначала выполните login")
            return
        
        base = parsed.base.upper()
        rates = RatesManager().get_exchange_rates_full()
        if base not in rates:
            print(f"Неизвестная базовая валюта '{base}'")
            return
        
        portfolio = PortfoliosManager().get_user_portfolio(loginned_user.user_id)
        if not portfolio.wallets:
            print("У пользователя нет кошельков.")
            return
        
        print(f"Портфель пользователя '{loginned_user.username}' (база: {base}):")

        for code, wallet in portfolio.wallets.items():
            # стоимость каждой валюты в base
            value_in_base = wallet.balance * (rates[code]["rate"] / rates[base]["rate"])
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
    parser = argparse.ArgumentParser(prog="buy")
    parser.add_argument("buy")
    parser.add_argument("-c", "--currency", required=True)
    parser.add_argument("-a", "--amount", required=True, type=float)

    try:
        parsed = parser.parse_args(args)

        loginned_user = UsersManager().get_loginned_user()
        if loginned_user is None:
            print("Сначала выполните login")
            return
        
        currency = parsed.currency.upper()
        amount = parsed.amount

        details = PortfoliosManager().buy_currency(loginned_user.user_id, currency, amount)
        print(f"Покупка выполнена: {details['amount']:.4f} {details['currency']} по курсу {details['rate']:,.2f} USD/{details['currency']}")
        print(f"Изменения в портфеле:")
        print(f"- {details['currency']}: было {details['before']:.4f} → стало {details['after']:.4f}")
        print(f"Оценочная стоимость покупки: {details['cost']:,.2f} USD")

    except SystemExit:
        print("Ошибка: требуется указать --currency и --amount. Пример: buy --currency BTC --amount 0.05")
    except CurrencyNotFoundError:
        print(f"{currency} не поддерживается.")
    except CurrencyRateNotFoundError:
        print(f"Не удалось получить курс для {currency}")
    except ValueError:
        print("'amount' должен быть положительным числом")
    except Exception as e:
        print(f"Ошибка: {e}")

def handle_sell(args: List[str]) -> None:
    """
    Обработчик команды sell. Продажа валюты из портфеля пользователя.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="sell")
    parser.add_argument("sell")
    parser.add_argument("-c", "--currency", required=True)
    parser.add_argument("-a", "--amount", required=True, type=float)

    try:
        parsed = parser.parse_args(args)

        loginned_user = UsersManager().get_loginned_user()
        if loginned_user is None:
            print("Сначала выполните login")
            return
        
        currency = parsed.currency.upper()
        amount = parsed.amount

        details = PortfoliosManager().sell_currency(loginned_user.user_id, currency, amount)
        print(f"Продажа выполнена: {details['amount']:.4f} {details['currency']} по курсу {details['rate']:,.2f} USD/{details['currency']}")
        print(f"Изменения в портфеле:")
        print(f"- {details['currency']}: было {details['before']:.4f} → стало {details['after']:.4f}")
        print(f"Оценочная выручка: {details['proceeds']:,.2f} USD")
        if details['usd_before'] is not None:
            print(f"USD: было {details['usd_before']:.2f} → стало {details['usd_after']:.2f}")

    except SystemExit:
        print("Ошибка: требуется указать --currency и --amount. Пример: sell --currency BTC --amount 0.01")
    except ValueError:
        print("'amount' должен быть положительным числом")
    except CurrencyNotFoundError:
        print(f"{currency} не поддерживается.")
    except CurrencyRateNotFoundError:
        print(f"Не удалось получить курс для {currency}")
    except WalletNotFoundError:
        print(f"Кошелёк для {currency} не найден.")
    except InsufficientFundsError:
        print("Недостаточно средств на кошельке.")
    except Exception as e:
        print(f"Ошибка: {e}")

# --- Новая команда ---
def handle_update_rates(args: List[str]) -> None:
    """
    Обработчик команды update-rates. Обновляет курсы валют из указанных источников.
    :param args: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(prog="update-rates")
    parser.add_argument("update-rates")
    parser.add_argument("--source", choices=["coingecko", "exchangerate"], required=False)

    try:
        parsed = parser.parse_args(args)
        source = parsed.source
        update_gecko = update_exchange = True
        if source == "coingecko":
            update_exchange = False
        elif source == "exchangerate":
            update_gecko = False
        RatesManager().update_pairs(update_gecko=update_gecko, update_exchange=update_exchange)
        if source:
            print(f"Курсы успешно обновлены из источника: {source}")
        else:
            print("Курсы успешно обновлены из всех источников.")
    except SystemExit:
        print("Ошибка: требуется указать правильные аргументы. Пример: update-rates [--source coingecko|exchangerate]")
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
    if cmd == "show-rates":
        handle_show_rates([cmd] + args)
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
    if cmd == "update-rates":
        handle_update_rates([cmd] + args)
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
            "\n  sell --currency <валюта> --amount <число>" \
            "\n  get-rate --from <валюта> --to <валюта>" \
            "\n  show-rates [--currency <валюта> ...] [--top N] [--base <валюта>]" \
            "\n  update-rates [--source coingecko|exchangerate]")
            continue
        try:
            args = shlex.split(command)
            cmd = args[0]
            if not command_router(cmd, args[1:]):
                print("Неизвестная команда. help для справки.")
        except Exception as e:
            print(f"Ошибка: {e}")
