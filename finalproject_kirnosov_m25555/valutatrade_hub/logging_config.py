import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

Path("logs").mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("actions")
logger.setLevel(logging.INFO)

handler = RotatingFileHandler(
    "logs/actions.log",
    maxBytes=1_000_000,
    backupCount=5,
    encoding="utf-8"
)

formatter = logging.Formatter(
    "%(levelname)s %(asctime)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S"
)
handler.setFormatter(formatter)
logger.addHandler(handler)