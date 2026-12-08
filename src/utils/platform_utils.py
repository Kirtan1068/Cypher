import platform
import os
import subprocess
import logging
from pathlib import Path

logger = logging.getLogger("platform-utils")

class PlatformManager:
    """
    Abstracts OS-specific operations for Cross-Platform compatibility.
    Supports: Windows, macOS (Darwin), Linux.
    """
    
    def __init__(self):
        self.os_name = platform.system()
        self.is_windows = self.os_name == "Windows"
        self.is_mac = self.os_name == "Darwin"
        self.is_linux = self.os_name == "Linux"
        
        logger.info(f"Platform detected: {self.os_name}")

    def get_home_dir(self):
        """Get user home directory safely"""
        return Path.home()

    def get_app_data_dir(self, app_name="Cypher"):
        """Get appropriate config/data directory for the OS"""
        home = self.get_home_dir()
        if self.is_windows:
            return home / "AppData" / "Local" / app_name
        elif self.is_mac:
            return home / "Library" / "Application Support" / app_name
        else:
            # Linux (XDG standard)
            xdg_config = os.environ.get("XDG_CONFIG_HOME", home / ".config")
            return Path(xdg_config) / app_name

    def open_file(self, path):
        """Open a file with the default system application"""
        try:
            if self.is_windows:
                os.startfile(path)
            elif self.is_mac:
                subprocess.run(["open", path], check=True)
            else:
                subprocess.run(["xdg-open", path], check=True)
        except Exception as e:
            logger.error(f"Failed to open file {path}: {e}")

    def open_app(self, app_name):
        """Launch an application by name"""
        try:
            logger.info(f"Launching app: {app_name}")
            if self.is_windows:
                # Try simple start first
                # Windows is tricky with just names, often needs full path or 'start'
                subprocess.Popen(f"start {app_name}", shell=True) 
            elif self.is_mac:
                subprocess.run(["open", "-a", app_name], check=True)
            else:
                # Linux often uses simple command names (e.g., 'firefox')
                subprocess.Popen(app_name, shell=True)
        except Exception as e:
            logger.error(f"Failed to open app {app_name}: {e}")

    def get_tesseract_path(self):
        """Get safe path for Tesseract OCR"""
        if self.is_windows:
            paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                os.environ.get("LOCALAPPDATA", "") + r"\Tesseract-OCR\tesseract.exe"
            ]
            for p in paths:
                if os.path.exists(p):
                    return p
            return None # Assume in PATH
        elif self.is_mac:
            # Homebrew default
            if os.path.exists("/usr/local/bin/tesseract"):
                return "/usr/local/bin/tesseract"
            if os.path.exists("/opt/homebrew/bin/tesseract"):
                return "/opt/homebrew/bin/tesseract"
            return "tesseract" # PATH
        else:
            return "tesseract" # Linux usually has it in /usr/bin

# Global instance
OS = PlatformManager()
