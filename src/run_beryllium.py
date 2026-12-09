import logging
import os

from gui.beryllium import Beryllium
from gui.tungsten_gui import TungstenGui
from log_handler import get_application_directory

if __name__ == "__main__":
    log_path = os.path.join(
        get_application_directory(),
        "multi-stager-logger.log",
    )
    logger_format = "%(asctime)s-%(levelname)s: %(name)s-%(message)s"
    logging.basicConfig(
        format=logger_format,
        datefmt='%Y-%m-%d %H:%M:%S',
        level=logging.INFO,
        filename=log_path,
        filemode="w",
        encoding="utf-8",
    )
    Beryllium()