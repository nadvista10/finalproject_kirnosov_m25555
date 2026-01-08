import argparse
import shlex
from valutatrade_hub.core.usecases import register_user

def handle_register(args):
	parser = argparse.ArgumentParser(prog="register")
	parser.add_argument("register")
	parser.add_argument("--username", required=True)
	parser.add_argument("--password", required=True)
	try:
		parsed = parser.parse_args(args)
		result = register_user(parsed.username, parsed.password)
		print(result)
	except SystemExit:
		# argparse вызывает SystemExit при ошибке, перехватываем чтобы не завершать CLI
		print("Ошибка: требуется указать --username и --password. Пример: register --username alice --password 1234")
	except Exception as e:
		print(f"Ошибка: {e}")

def command_router(cmd: str, args: list[str]) -> bool:
	"""
	Возвращает True если команда распознана и обработана, иначе False
	"""
	if cmd == "register":
		handle_register([cmd] + args)
		return True

	return False

def main():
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
			print("Доступные команды:\n  register --username <имя> --password <пароль>")
			continue
		try:
			args = shlex.split(command)
			cmd = args[0]
			if not command_router(cmd, args[1:]):
				print("Неизвестная команда. help для справки.")
		except Exception as e:
			print(f"Ошибка: {e}")
