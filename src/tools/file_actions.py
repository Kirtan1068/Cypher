import os
import sys
import logging
import subprocess
import platform
import shutil
import pyperclip
from typing import List, Optional

logger = logging.getLogger("file-actions")

class FileActions:
    def __init__(self):
        pass

    def _is_safe_path(self, path):
        """Check if path is safe to modify"""
        abs_path = os.path.abspath(path).lower()
        
        # CRITICAL SYSTEM PROTECTION: Block deletion of essential Windows files/folders
        critical_paths = [
            "c:\\windows",
            "c:\\program files",
            "c:\\program files (x86)",
            "c:\\programdata",
            "c:\\system volume information",
            "c:\\$recycle.bin",
            "c:\\recovery",
            "c:\\perflogs",
            "c:\\boot",
            "c:\\bootmgr",
            "c:\\pagefile.sys",
            "c:\\hiberfil.sys",
            "c:\\swapfile.sys",
        ]
        
        # Block if path is in or under critical system directories
        for critical in critical_paths:
            if abs_path.startswith(critical):
                logging.warning(f"Safety Block: {path} is a critical system file/folder.")
                return False
        
        # Block essential file extensions
        critical_extensions = [".sys", ".dll", ".exe", ".ini", ".dat"]
        if any(abs_path.endswith(ext) for ext in critical_extensions):
            # Allow user-created exe/dll in safe locations
            user_home = os.path.abspath(os.path.expanduser("~")).lower()
            d_drive = "d:\\"
            if not (abs_path.startswith(user_home) or abs_path.startswith(d_drive)):
                logging.warning(f"Safety Block: {path} has critical extension outside user directories.")
                return False
        
        # Additional protection for user system folders
        restricted_subs = ["appdata\\roaming\\microsoft\\windows\\start menu", "ntuser.dat", "cookies"]
        for sub in restricted_subs:
            if sub in abs_path:
                logging.warning(f"Safety Block: {path} contains restricted subfolder '{sub}'.")
                return False
                 
        return True

    def _quick_file_search(self, filename) -> List[str]:
        """Quick internal file search that returns paths only"""
        matches = []
        try:
            # Use Windows Search
            ps_command = f"""
            $query = "SELECT System.ItemPathDisplay FROM SystemIndex WHERE System.FileName LIKE '%{filename}%'"
            $connection = New-Object -ComObject ADODB.Connection
            $connection.Open("Provider=Search.CollatorDSO;Extended Properties='Application=Windows'")
            $recordset = $connection.Execute($query)
            
            while (-not $recordset.EOF) {{
                Write-Output $recordset.Fields.Item("System.ItemPathDisplay").Value
                $recordset.MoveNext()
            }}
            
            $recordset.Close()
            $connection.Close()
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0 and result.stdout.strip():
                matches = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]
                return matches[:10]
        except:
            pass
        return matches

    def search_file(self, filename):
        """
        Ultra-fast file search using Windows Search indexing.
        Falls back to manual search if indexing unavailable.
        """
        matches = self._quick_file_search(filename)
        
        if matches:
            if len(matches) == 1:
                filename_only = os.path.basename(matches[0])
                location = os.path.dirname(matches[0])
                return f"Found '{filename_only}' in {location}. Should I open it?"
            else:
                # Multiple matches - show only filenames with numbers
                file_list = []
                for i, path in enumerate(matches, 1):
                    filename_only = os.path.basename(path)
                    parent_folder = os.path.basename(os.path.dirname(path))
                    file_list.append(f"{i}. {filename_only} (in {parent_folder})")
                
                files_str = "\n".join(file_list)
                return f"Found {len(matches)} files:\n{files_str}\n\nWhich one would you like to open? (Say the number)"
        
        # Fallback to manual search if no results
        return self._manual_search(filename)

    def _manual_search(self, filename):
        """Fallback manual search"""
        matches = []
        search_paths = ["C:\\"]
        if os.path.exists("D:\\"):
            search_paths.append("D:\\")
        
        for root_path in search_paths:
            for root, dirs, files in os.walk(root_path):
                # Skip system folders
                exclude_dirs = {
                    "Windows", "System Volume Information", "$Recycle.Bin",
                    "ProgramData", "Recovery", "PerfLogs", "AppData",
                    "node_modules", ".git", ".vscode", ".idea", "venv", "env",
                    "__pycache__", "dist", "build", "target", "bin", "obj"
                }
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in exclude_dirs]
                
                if filename.lower() in [f.lower() for f in files]:
                    actual_file = next(f for f in files if f.lower() == filename.lower())
                    full_path = os.path.join(root, actual_file)
                    matches.append(full_path)
                    if len(matches) >= 10:
                        break
            if len(matches) >= 10:
                break
        
        if not matches:
            return "File not found."
        elif len(matches) == 1:
            filename_only = os.path.basename(matches[0])
            location = os.path.dirname(matches[0])
            return f"Found '{filename_only}' in {location}. Should I open it?"
        else:
            file_list = []
            for i, path in enumerate(matches, 1):
                filename_only = os.path.basename(path)
                parent_folder = os.path.basename(os.path.dirname(path))
                file_list.append(f"{i}. {filename_only} (in {parent_folder})")
            
            files_str = "\n".join(file_list)
            return f"Found {len(matches)} files:\n{files_str}\n\nWhich one would you like to open? (Say the number)"

    def open_file(self, path):
        """Open any file using default system app"""
        # If path is a number (from search results), we can't handle it here directly without state.
        # But ActionHandler might resolve it. Assuming absolute path here.
        if not os.path.exists(path): return "File not found."
        try:
            os.startfile(path)
            return f"Opened {os.path.basename(path)}"
        except Exception as e:
            return f"Failed to open file: {e}"

    def create_file(self, path, content):
        """Create a new file"""
        if not self._is_safe_path(path): return "Action blocked: Cannot create files in system directories."
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content or "")
            return f"Created file {path}"
        except Exception as e:
            return f"Failed to create file: {e}"

    def delete_file(self, path):
        """Delete a file"""
        if not os.path.exists(path): return "File not found."
        if not self._is_safe_path(path): return "Action blocked: Cannot delete files from system directories."
        try:
            os.remove(path)
            return f"Deleted {path}"
        except Exception as e:
            return f"Failed to delete file: {e}"

    def read_file(self, path):
        """Read file content"""
        if not os.path.exists(path): return "File not found."
        if not self._is_safe_path(path): return "Action blocked: Cannot read system files."
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()[:2000] # Limit output
        except Exception as e:
            return f"Failed to read file: {e}"

    def copy_file_path(self, filename):
        """Copy file path to clipboard"""
        try:
            matches = self._quick_file_search(filename)
            if matches and len(matches) > 0:
                path = matches[0]
                pyperclip.copy(path)
                return f"Copied path: {path}"
            return "File not found."
        except Exception as e:
             return f"Failed to copy path: {e}"

    def open_file_location(self, filename):
        """Open file location in Explorer"""
        try:
            matches = self._quick_file_search(filename)
            if not matches: return "File not found."
            path = matches[0]
            subprocess.run(f'explorer /select,"{path}"', shell=True)
            return f"Opened location of {os.path.basename(path)}"
        except Exception as e:
            return f"Failed to open location: {e}"
