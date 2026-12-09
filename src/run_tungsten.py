import logging
from gui.beryllium import Beryllium
from gui.tungsten_gui import TungstenGui
from log_handler import configure_logging

if __name__ == "__main__":
    configure_logging()
    TungstenGui()