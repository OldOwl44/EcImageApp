import logging

from ec_image.config.paths import app_dir

APP_ROOT = app_dir()
LOG_DIR = APP_ROOT / "log"
LOG_DIR.mkdir(parents=True, exist_ok=True)

RUNTIME_LOG = LOG_DIR / "runtime_info.log"
ERROR_LOG = LOG_DIR / "error.log"

LOGGING_CONFIG = {
    "version": 1,
    # 既存 logger を削除しない
    "disable_existing_loggers": False,
    # ---- formatters ----
    "formatters": {
        "default": {
            "format": "[%(levelname)s] %(asctime)s : %(message)s - (IN %(filename)s)"
        },
    },
    # ---- filters ----
    "filters": {
        "max_warning": {
            "()": "ec_image.logging.config.MaxLevelFilter",
            "max_level": logging.WARNING,  # logging.WARNING
        },
    },
    # ---- handlers ----
    "handlers": {
        "runtime_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "INFO",
            "formatter": "default",
            "filters": ["max_warning"],
            "filename": str(RUNTIME_LOG),
            "maxBytes": 1_000_000,
            "backupCount": 5,
            "encoding": "utf-8",
        },
        "error_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "ERROR",
            "formatter": "default",
            "filename": str(ERROR_LOG),
            "maxBytes": 1_000_000,
            "backupCount": 5,
            "encoding": "utf-8",
        },
    },
    # ---- loggers ----
    "loggers": {
        "ec_image": {
            "level": "DEBUG",
            "handlers": ["runtime_file", "error_file"],
            "propagate": False,
        }
    },
}


class MaxLevelFilter(logging.Filter):
    def __init__(self, max_level: int):
        super().__init__()
        self.max_level = max_level

    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno <= self.max_level
