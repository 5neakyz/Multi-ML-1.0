import logging
import os
import sys
from logging.handlers import RotatingFileHandler


LOG_SIZE_LIMIT_KB = 30_000
LOG_SIZE_LIMIT_BYTES = LOG_SIZE_LIMIT_KB * 1024


def get_application_directory():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def trim_log_file(path):
    try:
        if os.path.getsize(path) > LOG_SIZE_LIMIT_BYTES:
            with open(path, "w", encoding="utf-8"):
                pass
    except FileNotFoundError:
        pass
    except OSError:
        pass


def configure_logging(log_name="multi-stager-logger.log", level=logging.INFO):
    application_dir = get_application_directory()
    os.makedirs(application_dir, exist_ok=True)
    log_path = os.path.join(application_dir, log_name)
    trim_log_file(log_path)

    logger = logging.getLogger()
    logger.setLevel(level)

    for handler in list(logger.handlers):
        if getattr(handler, "_multi_stager_handler", False):
            logger.removeHandler(handler)

    handler = RotatingFileHandler(
        log_path,
        maxBytes=LOG_SIZE_LIMIT_BYTES,
        backupCount=1,
        encoding="utf-8",
    )
    handler._multi_stager_handler = True
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
    )
    logger.addHandler(handler)
    return log_path
