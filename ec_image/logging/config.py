import logging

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
            "max_level": 30,  # logging.WARNING
        },
    },
    # ---- handlers ----
    "handlers": {
        "runtime_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "INFO",
            "formatter": "default",
            "filters": ["max_warning"],
            "filename": "log/runtime_info.log",
            "encoding": "utf-8",
        },
        "error_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "ERROR",
            "formatter": "default",
            "filename": "log/error.log",
            "encoding": "utf-8",
        },
        "console": {
            "class": "logging.StreamHandler",
            "level": "DEBUG",
            "formatter": "default",
        },
    },
    # ---- loggers ----
    "loggers": {
        "ec_image": {
            "level": "DEBUG",
            "handlers": ["runtime_file", "error_file", "console"],
            "propagate": False,
        }
    },
}


class MaxLevelFilter(logging.Filter):
    def __init__(self, max_level: int):
        self.max_level = max_level

    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno <= self.max_level
