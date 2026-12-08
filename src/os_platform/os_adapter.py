"""
OS Adapter - Cross-Platform Abstraction Layer
Provides unified interface for OS-specific operations across Windows, macOS, and Linux.
"""
import platform
import subprocess
import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger("os-adapter")

class OSAdapter(ABC):
    """Abstract base class for OS-specific adapters"""
    
    def __init__(self):
        self.os_name = platform.system()
        self.os_version = platform.release()
    
    @abstractmethod
    def list_applications(self) -> List[Dict[str, str]]:
        """List all installed applications"""
        pass
    
    @abstractmethod
    def launch_app(self, app_name: str, args: List[str] = None) -> bool:
        """Launch an application by name"""
        pass
    
    @abstractmethod
    def close_app(self, app_name: str) -> bool:
        """Close a running application"""
        pass
    
    @abstractmethod
    def get_running_apps(self) -> List[str]:
        """Get list of currently running applications"""
        pass
    
    @abstractmethod
    def get_file_manager_path(self) -> str:
        """Get path to the system file manager"""
        pass
    
    @abstractmethod
    def open_file_manager(self, path: str = None) -> bool:
        """Open file manager at specified path"""
        pass
    
    @abstractmethod
    def execute_command(self, command: str, shell: bool = True) -> Dict[str, Any]:
        """Execute a system command"""
        pass
    
    @abstractmethod
    def get_clipboard_content(self) -> str:
        """Get clipboard content"""
        pass
    
    @abstractmethod
    def set_clipboard_content(self, content: str) -> bool:
        """Set clipboard content"""
        pass
    
    @staticmethod
    def get_adapter() -> 'OSAdapter':
        """Factory method to get the appropriate OS adapter"""
        system = platform.system()
        
        if system == "Windows":
            return WindowsAdapter()
        elif system == "Darwin":
            return MacOSAdapter()
        elif system == "Linux":
            return LinuxAdapter()
        else:
            raise NotImplementedError(f"OS {system} is not supported")


class WindowsAdapter(OSAdapter):
    """Windows-specific adapter"""
    
    def list_applications(self) -> List[Dict[str, str]]:
        """List installed Windows applications"""
        apps = []
        try:
            ps_command = "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json"
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0:
                import json
                data = json.loads(result.stdout)
                if isinstance(data, dict):
                    data = [data]
                apps = [{"name": item["Name"], "id": item["AppID"]} for item in data]
        except Exception as e:
            logger.error(f"Error listing Windows apps: {e}")
        
        return apps
    
    def launch_app(self, app_name: str, args: List[str] = None) -> bool:
        """Launch Windows application"""
        try:
            if args:
                cmd = f'Start-Process "{app_name}" -ArgumentList "{",".join(args)}"'
            else:
                cmd = f'Start-Process "{app_name}"'
            
            result = subprocess.run(
                ["powershell", "-Command", cmd],
                capture_output=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Error launching app {app_name}: {e}")
            return False
    
    def close_app(self, app_name: str) -> bool:
        """Close Windows application"""
        try:
            cmd = f'Stop-Process -Name "{app_name}" -Force -ErrorAction SilentlyContinue'
            result = subprocess.run(
                ["powershell", "-Command", cmd],
                capture_output=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Error closing app {app_name}: {e}")
            return False
    
    def get_running_apps(self) -> List[str]:
        """Get running Windows processes"""
        try:
            cmd = 'Get-Process | Where-Object {$_.MainWindowTitle -ne ""} | Select-Object ProcessName | ConvertTo-Json'
            result = subprocess.run(
                ["powershell", "-Command", cmd],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0:
                import json
                data = json.loads(result.stdout)
                if isinstance(data, dict):
                    data = [data]
                return [item["ProcessName"] for item in data]
        except Exception as e:
            logger.error(f"Error getting running apps: {e}")
        
        return []
    
    def get_file_manager_path(self) -> str:
        """Get Windows Explorer path"""
        return "explorer.exe"
    
    def open_file_manager(self, path: str = None) -> bool:
        """Open Windows Explorer"""
        try:
            if path:
                subprocess.Popen(["explorer", path], creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                subprocess.Popen(["explorer"], creationflags=subprocess.CREATE_NO_WINDOW)
            return True
        except Exception as e:
            logger.error(f"Error opening file manager: {e}")
            return False
    
    def execute_command(self, command: str, shell: bool = True) -> Dict[str, Any]:
        """Execute PowerShell command"""
        try:
            result = subprocess.run(
                ["powershell", "-Command", command],
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_clipboard_content(self) -> str:
        """Get Windows clipboard content"""
        try:
            result = subprocess.run(
                ["powershell", "-Command", "Get-Clipboard"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return result.stdout.strip() if result.returncode == 0 else ""
        except Exception as e:
            logger.error(f"Error getting clipboard: {e}")
            return ""
    
    def set_clipboard_content(self, content: str) -> bool:
        """Set Windows clipboard content"""
        try:
            cmd = f'Set-Clipboard -Value "{content}"'
            result = subprocess.run(
                ["powershell", "-Command", cmd],
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Error setting clipboard: {e}")
            return False


class MacOSAdapter(OSAdapter):
    """macOS-specific adapter"""
    
    def list_applications(self) -> List[Dict[str, str]]:
        """List installed macOS applications"""
        apps = []
        app_dirs = [Path("/Applications"), Path.home() / "Applications"]
        
        for app_dir in app_dirs:
            if app_dir.exists():
                for app in app_dir.glob("*.app"):
                    apps.append({"name": app.stem, "path": str(app)})
        
        return apps
    
    def launch_app(self, app_name: str, args: List[str] = None) -> bool:
        """Launch macOS application"""
        try:
            cmd = ["open", "-a", app_name]
            if args:
                cmd.extend(args)
            subprocess.Popen(cmd)
            return True
        except Exception as e:
            logger.error(f"Error launching app {app_name}: {e}")
            return False
    
    def close_app(self, app_name: str) -> bool:
        """Close macOS application"""
        try:
            subprocess.run(["osascript", "-e", f'quit app "{app_name}"'], timeout=10)
            return True
        except Exception as e:
            logger.error(f"Error closing app {app_name}: {e}")
            return False
    
    def get_running_apps(self) -> List[str]:
        """Get running macOS applications"""
        try:
            result = subprocess.run(
                ["osascript", "-e", 'tell application "System Events" to get name of every process whose background only is false'],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return [app.strip() for app in result.stdout.split(",")]
        except Exception as e:
            logger.error(f"Error getting running apps: {e}")
        return []
    
    def get_file_manager_path(self) -> str:
        """Get Finder path"""
        return "Finder"
    
    def open_file_manager(self, path: str = None) -> bool:
        """Open Finder"""
        try:
            if path:
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["open", str(Path.home())])
            return True
        except Exception as e:
            logger.error(f"Error opening file manager: {e}")
            return False
    
    def execute_command(self, command: str, shell: bool = True) -> Dict[str, Any]:
        """Execute shell command on macOS"""
        try:
            result = subprocess.run(
                command,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_clipboard_content(self) -> str:
        """Get macOS clipboard content"""
        try:
            result = subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=5)
            return result.stdout if result.returncode == 0 else ""
        except Exception as e:
            logger.error(f"Error getting clipboard: {e}")
            return ""
    
    def set_clipboard_content(self, content: str) -> bool:
        """Set macOS clipboard content"""
        try:
            process = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
            process.communicate(content.encode())
            return process.returncode == 0
        except Exception as e:
            logger.error(f"Error setting clipboard: {e}")
            return False


class LinuxAdapter(OSAdapter):
    """Linux-specific adapter"""
    
    def list_applications(self) -> List[Dict[str, str]]:
        """List installed Linux applications"""
        apps = []
        desktop_dirs = [
            Path("/usr/share/applications"),
            Path.home() / ".local" / "share" / "applications"
        ]
        
        for desktop_dir in desktop_dirs:
            if desktop_dir.exists():
                for desktop_file in desktop_dir.glob("*.desktop"):
                    try:
                        with open(desktop_file, 'r') as f:
                            content = f.read()
                            name = exec_cmd = ""
                            for line in content.split('\n'):
                                if line.startswith("Name="):
                                    name = line.split("=", 1)[1]
                                elif line.startswith("Exec="):
                                    exec_cmd = line.split("=", 1)[1]
                            if name:
                                apps.append({"name": name, "exec": exec_cmd})
                    except Exception as e:
                        logger.debug(f"Error reading {desktop_file}: {e}")
        
        return apps
    
    def launch_app(self, app_name: str, args: List[str] = None) -> bool:
        """Launch Linux application"""
        try:
            cmd = [app_name]
            if args:
                cmd.extend(args)
            subprocess.Popen(cmd)
            return True
        except Exception as e:
            logger.error(f"Error launching app {app_name}: {e}")
            return False
    
    def close_app(self, app_name: str) -> bool:
        """Close Linux application"""
        try:
            subprocess.run(["pkill", app_name], timeout=10)
            return True
        except Exception as e:
            logger.error(f"Error closing app {app_name}: {e}")
            return False
    
    def get_running_apps(self) -> List[str]:
        """Get running Linux processes"""
        try:
            result = subprocess.run(["ps", "-eo", "comm"], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                return [line.strip() for line in result.stdout.split('\n') if line.strip()]
        except Exception as e:
            logger.error(f"Error getting running apps: {e}")
        return []
    
    def get_file_manager_path(self) -> str:
        """Get Linux file manager"""
        # Try common file managers
        for fm in ["nautilus", "dolphin", "thunar", "pcmanfm", "nemo"]:
            try:
                subprocess.run(["which", fm], capture_output=True, timeout=5)
                return fm
            except:
                continue
        return "xdg-open"
    
    def open_file_manager(self, path: str = None) -> bool:
        """Open Linux file manager"""
        try:
            fm = self.get_file_manager_path()
            if path:
                subprocess.Popen([fm, path])
            else:
                subprocess.Popen([fm, str(Path.home())])
            return True
        except Exception as e:
            logger.error(f"Error opening file manager: {e}")
            return False
    
    def execute_command(self, command: str, shell: bool = True) -> Dict[str, Any]:
        """Execute shell command on Linux"""
        try:
            result = subprocess.run(
                command,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_clipboard_content(self) -> str:
        """Get Linux clipboard content"""
        try:
            result = subprocess.run(["xclip", "-selection", "clipboard", "-o"], 
                                    capture_output=True, text=True, timeout=5)
            return result.stdout if result.returncode == 0 else ""
        except Exception as e:
            logger.error(f"Error getting clipboard: {e}")
            return ""
    
    def set_clipboard_content(self, content: str) -> bool:
        """Set Linux clipboard content"""
        try:
            process = subprocess.Popen(["xclip", "-selection", "clipboard"], stdin=subprocess.PIPE)
            process.communicate(content.encode())
            return process.returncode == 0
        except Exception as e:
            logger.error(f"Error setting clipboard: {e}")
            return False


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    adapter = OSAdapter.get_adapter()
    print(f"OS Adapter: {adapter.__class__.__name__}")
    print(f"File Manager: {adapter.get_file_manager_path()}")
    apps = adapter.list_applications()
    print(f"Found {len(apps)} applications")
