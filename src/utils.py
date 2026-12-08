import sys
import os

def get_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
        # If running from src, go up one level
        if os.path.basename(base_path) == "src":
            base_path = os.path.dirname(base_path)

    return os.path.join(base_path, relative_path)
