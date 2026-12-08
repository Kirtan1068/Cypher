"""
System Scanner - Deep Device Intelligence
Continuously scans and indexes applications, files, and hardware to build comprehensive device knowledge.
"""
import os
import platform
import subprocess
import logging
import json
from pathlib import Path
from typing import List, Dict, Any
import psutil
from datetime import datetime

logger = logging.getLogger("system-scanner")

class Application:
    """Represents an installed application"""
    def __init__(self, name: str, path: str, version: str = "", icon: str = ""):
        self.name = name
        self.path = path
        self.version = version
        self.icon = icon
        self.capabilities = []
        self.shortcuts = {}
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "path": self.path,
            "version": self.version,
            "icon": self.icon,
            "capabilities": self.capabilities,
            "shortcuts": self.shortcuts
        }

class SystemScanner:
    """Scans the system for applications, files, and hardware information"""
    
    def __init__(self):
        self.os_type = platform.system()
        self.cache_dir = Path.home() / ".cypher" / "system_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
    def scan_applications(self) -> List[Application]:
        """Discover all installed applications"""
        logger.info("Scanning installed applications...")
        
        if self.os_type == "Windows":
            return self._scan_windows_apps()
        elif self.os_type == "Darwin":
            return self._scan_macos_apps()
        elif self.os_type == "Linux":
            return self._scan_linux_apps()
        return []
    
    def _scan_windows_apps(self) -> List[Application]:
        """Scan Windows applications using PowerShell"""
        apps = []
        
        try:
            # Method 1: Get-StartApps (installed apps in Start Menu)
            ps_command = """
            Get-StartApps | ForEach-Object {
                [PSCustomObject]@{
                    Name = $_.Name
                    AppID = $_.AppID
                }
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0 and result.stdout.strip():
                data = json.loads(result.stdout)
                if isinstance(data, dict):
                    data = [data]
                
                for item in data:
                    app = Application(
                        name=item.get("Name", ""),
                        path=item.get("AppID", "")
                    )
                    apps.append(app)
            
            # Method 2: Scan common installation directories
            program_dirs = [
                Path(os.environ.get("ProgramFiles", "C:\\Program Files")),
                Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")),
                Path.home() / "AppData" / "Local" / "Programs"
            ]
            
            for prog_dir in program_dirs:
                if prog_dir.exists():
                    for item in prog_dir.iterdir():
                        if item.is_dir():
                            # Look for .exe files
                            exe_files = list(item.glob("*.exe"))
                            if exe_files:
                                app = Application(
                                    name=item.name,
                                    path=str(exe_files[0])
                                )
                                apps.append(app)
                                
        except Exception as e:
            logger.error(f"Error scanning Windows apps: {e}")
        
        logger.info(f"Found {len(apps)} applications")
        return apps
    
    def _scan_macos_apps(self) -> List[Application]:
        """Scan macOS applications"""
        apps = []
        app_dirs = [Path("/Applications"), Path.home() / "Applications"]
        
        for app_dir in app_dirs:
            if app_dir.exists():
                for item in app_dir.glob("*.app"):
                    app = Application(
                        name=item.stem,
                        path=str(item)
                    )
                    apps.append(app)
        
        return apps
    
    def _scan_linux_apps(self) -> List[Application]:
        """Scan Linux applications from .desktop files"""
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
                            name = ""
                            exec_path = ""
                            for line in content.split('\n'):
                                if line.startswith("Name="):
                                    name = line.split("=", 1)[1]
                                elif line.startswith("Exec="):
                                    exec_path = line.split("=", 1)[1]
                            
                            if name and exec_path:
                                app = Application(name=name, path=exec_path)
                                apps.append(app)
                    except Exception as e:
                        logger.warning(f"Error reading {desktop_file}: {e}")
        
        return apps
    
    def index_files(self, directories: List[str] = None) -> List[Dict[str, Any]]:
        """Index user files for fast search"""
        if directories is None:
            # Default to user directories
            directories = [
                str(Path.home() / "Documents"),
                str(Path.home() / "Desktop"),
                str(Path.home() / "Downloads")
            ]
        
        logger.info(f"Indexing files in: {directories}")
        file_index = []
        
        for directory in directories:
            dir_path = Path(directory)
            if not dir_path.exists():
                continue
            
            try:
                for file_path in dir_path.rglob("*"):
                    if file_path.is_file():
                        try:
                            stat = file_path.stat()
                            file_info = {
                                "path": str(file_path),
                                "name": file_path.name,
                                "extension": file_path.suffix,
                                "size": stat.st_size,
                                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                                "created": datetime.fromtimestamp(stat.st_ctime).isoformat()
                            }
                            file_index.append(file_info)
                        except Exception as e:
                            logger.debug(f"Error indexing {file_path}: {e}")
            except Exception as e:
                logger.error(f"Error scanning directory {directory}: {e}")
        
        logger.info(f"Indexed {len(file_index)} files")
        return file_index
    
    def get_hardware_profile(self) -> Dict[str, Any]:
        """Get comprehensive hardware information"""
        logger.info("Profiling hardware...")
        
        profile = {
            "os": {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor()
            },
            "cpu": {
                "physical_cores": psutil.cpu_count(logical=False),
                "logical_cores": psutil.cpu_count(logical=True),
                "frequency": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else {}
            },
            "memory": {
                "total": psutil.virtual_memory().total,
                "available": psutil.virtual_memory().available,
                "percent": psutil.virtual_memory().percent
            },
            "disk": []
        }
        
        # Disk information
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                profile["disk"].append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "fstype": partition.fstype,
                    "total": usage.total,
                    "used": usage.used,
                    "free": usage.free,
                    "percent": usage.percent
                })
            except Exception as e:
                logger.debug(f"Error getting disk info for {partition.device}: {e}")
        
        return profile
    
    def save_cache(self, data: Dict[str, Any], cache_name: str):
        """Save scan results to cache"""
        cache_file = self.cache_dir / f"{cache_name}.json"
        try:
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Cache saved: {cache_file}")
        except Exception as e:
            logger.error(f"Error saving cache: {e}")
    
    def load_cache(self, cache_name: str) -> Dict[str, Any]:
        """Load cached scan results"""
        cache_file = self.cache_dir / f"{cache_name}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading cache: {e}")
        return {}
    
    def full_scan(self) -> Dict[str, Any]:
        """Perform a complete system scan"""
        logger.info("Starting full system scan...")
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "applications": [app.to_dict() for app in self.scan_applications()],
            "files": self.index_files(),
            "hardware": self.get_hardware_profile()
        }
        
        self.save_cache(results, "system_scan")
        logger.info("Full system scan complete")
        return results

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scanner = SystemScanner()
    results = scanner.full_scan()
    print(f"Scan complete: {len(results['applications'])} apps, {len(results['files'])} files")
