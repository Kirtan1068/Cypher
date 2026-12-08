import os
import sys
import logging
import subprocess
import platform
import time
import pyautogui
import psutil
import webbrowser
try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None
import pyperclip
from typing import Optional

logger = logging.getLogger("system-actions")

class SystemActions:
    def __init__(self):
        pass

    # --- Power Management ---
    def shutdown_pc(self, confirmed=False):
        """Shutdown the computer"""
        if not confirmed:
            return "Please confirm that you want to shutdown the PC."
        
        system = platform.system()
        if system == "Windows":
            os.system("shutdown /s /t 10")
        elif system == "Linux":
            os.system("shutdown now")
        elif system == "Darwin":
            os.system("sudo shutdown -h now")
        return "Shutting down system in 10 seconds..."

    def restart_pc(self, confirmed=False):
        """Restart the computer"""
        if not confirmed:
            return "Please confirm that you want to restart the PC."
        
        system = platform.system()
        if system == "Windows":
            os.system("shutdown /r /t 10")
        elif system == "Linux":
            os.system("reboot")
        elif system == "Darwin":
            os.system("sudo shutdown -r now")
        return "Restarting system in 10 seconds..."

    def sleep_pc(self):
        """Put computer to sleep"""
        system = platform.system()
        if system == "Windows":
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        elif system == "Darwin":
            os.system("pmset sleepnow")
        elif system == "Linux":
            os.system("systemctl suspend")
        return "Putting system to sleep..."

    def lock_pc(self):
        """Lock the computer"""
        system = platform.system()
        if system == "Windows":
            os.system("rundll32.exe user32.dll,LockWorkStation")
        elif system == "Darwin":
            os.system("/System/Library/CoreServices/Menu\\ Extras/User.menu/Contents/Resources/CGSession -suspend")
        return "System locked."

    def cancel_shutdown(self):
        """Cancel a pending shutdown"""
        system = platform.system()
        if system == "Windows":
            os.system("shutdown /a")
            return "Shutdown canceled."
        return "Cancel shutdown not supported on this OS."

    # --- System Info ---
    def system_info(self):
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        return f"CPU Usage: {cpu}%, RAM Usage: {ram}%"

    def get_battery_status(self):
        try:
            battery = psutil.sensors_battery()
            if not battery:
                return "Battery status unavailable (Desktop?)."
            percent = battery.percent
            plugged = "Plugged In" if battery.power_plugged else "On Battery"
            return f"Battery: {percent}% ({plugged})"
        except Exception as e:
            return f"Battery check failed: {e}"

    def get_clipboard(self):
        return pyperclip.paste()

    # --- Hardware Control ---
    def set_brightness(self, level):
        """Set screen brightness (0-100 or relative +10/-10)"""
        if not sbc: return "Brightness control library not available."
        try:
            current = sbc.get_brightness()
            if not current: return "Could not get current brightness."
            current_val = current[0]
            
            target = 50 # Default
            
            # Handle relative changes
            level_str = str(level).strip().lower()
            
            if level_str.startswith("+") or "increase" in level_str or "up" in level_str:
                import re
                nums = re.findall(r'\d+', level_str)
                change = int(nums[0]) if nums else 10
                target = min(100, current_val + change)
                
            elif level_str.startswith("-") or "decrease" in level_str or "down" in level_str or "low" in level_str:
                import re
                nums = re.findall(r'\d+', level_str)
                change = int(nums[0]) if nums else 10
                target = max(0, current_val - change)
                
            else:
                import re
                nums = re.findall(r'\d+', level_str)
                if nums:
                    target = int(nums[0])
                else:
                    return "Invalid brightness level."

            sbc.set_brightness(target)
            return f"Brightness set to {target}%"
        except Exception as e:
            return f"Failed to set brightness: {e}"

    # --- App Management ---
    def open_app(self, name):
        logging.info(f"Attempting to open app: {name}")
        try:
            # Method 1: PowerShell Get-StartApps (Best for installed apps)
            cmd = f"""
            $app = Get-StartApps -Name "{name}" | Select-Object -First 1
            if ($app) {{
                Start-Process "shell:AppsFolder\\$($app.AppID)"
                Write-Output "Found"
            }} else {{
                Write-Output "NotFound"
            }}
            """
            result = subprocess.run(["powershell", "-Command", cmd], capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            
            if "Found" in result.stdout:
                return f"Opening {name}..."
            
            # Method 2: os.startfile (Good for system apps)
            try:
                os.startfile(name)
                return f"Opening {name}..."
            except:
                pass

            return f"Could not find app: {name}"

        except Exception as e:
            logging.error(f"App Launch Error: {e}")
            return f"Failed to open {name}: {e}"

    def switch_app(self, name):
        logging.info(f"Switching to app: {name}")
        try:
            cmd = f"""
            $wshell = New-Object -ComObject wscript.shell
            if ($wshell.AppActivate('{name}')) {{
                Write-Output "Success"
            }} else {{
                Write-Output "Failed"
            }}
            """
            result = subprocess.run(["powershell", "-Command", cmd], capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            
            if "Success" in result.stdout:
                return f"Switched to {name}"
            else:
                return f"Could not find a window named '{name}'. Try 'open {name}' instead."
        except Exception as e:
            return f"Switch App Error: {e}"

    def close_app(self, name):
        # Safety: Block closing critical apps
        critical_apps = ["explorer.exe", "cypher.exe", "python.exe", "system", "registry", "cmd.exe", "powershell.exe"]
        if name.lower() in critical_apps or name.lower() in [c.replace(".exe", "") for c in critical_apps]:
            return f"Action blocked: Cannot close critical system app '{name}'."

        # Mapping for common apps
        PROCESS_MAP = {
            "visual studio code": "code", "vscode": "code", "vs code": "code",
            "chrome": "chrome", "google chrome": "chrome",
            "edge": "msedge",
            "firefox": "firefox",
            "notepad": "notepad",
            "calculator": "calculatorapp", "calc": "calculatorapp",
            "spotify": "spotify",
            "discord": "discord",
            "whatsapp": "whatsapp",
            "word": "winword", "excel": "excel", "powerpoint": "powerpnt",
            "vlc": "vlc",
            "snipping tool": "SnippingTool",
            "task manager": "Taskmgr",
            "settings": "SystemSettings",
            "explorer": "explorer",
            "cmd": "cmd",
            "terminal": "WindowsTerminal"
        }
        
        # 1. Try PROCESS_MAP
        mapped_process = PROCESS_MAP.get(name.lower())
        
        if mapped_process:
            target = mapped_process if mapped_process.endswith(".exe") else mapped_process + ".exe"
            logging.info(f"Closing mapped process: {target}")
            cmd = f"taskkill /F /IM {target} /T"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if result.returncode == 0 or "SUCCESS" in result.stdout:
                return f"Closed {name} ({target})"

        # 2. Dynamic Search: Window Title (PowerShell)
        try:
            logging.info(f"Searching processes by Window Title: *{name}*")
            ps_cmd = f"Get-Process | Where-Object {{$_.MainWindowTitle -like '*{name}*'}} | Select-Object -ExpandProperty Id"
            result = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            
            pids = [p.strip() for p in result.stdout.splitlines() if p.strip()]
            
            if pids:
                killed_count = 0
                for pid in pids:
                    subprocess.run(f"taskkill /F /PID {pid} /T", shell=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
                    killed_count += 1
                return f"Closed {killed_count} app(s) matching '{name}'."
                
        except Exception as e:
            logging.error(f"Window title search failed: {e}")

        # 3. Fallback: Fuzzy Process Name Search (psutil)
        killed_list = []
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if name.lower() in proc.info['name'].lower():
                    proc.kill()
                    killed_list.append(proc.info['name'])
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        if killed_list:
            return f"Closed processes: {', '.join(list(set(killed_list))[:3])}"
            
        return f"Could not find any running app or window named '{name}'."

    def minimize_app(self, name):
        logging.info(f"Minimizing window: {name}")
        try:
            if name.lower() == "all" or name.lower() == "everything":
                cmd = "(New-Object -ComObject Shell.Application).MinimizeAll()"
                subprocess.run(["powershell", "-Command", cmd], creationflags=subprocess.CREATE_NO_WINDOW)
                return "Minimized all windows."

            # Minimize specific app
            switch_result = self.switch_app(name)
            if "Could not find" in switch_result:
                return switch_result
            
            time.sleep(0.5)
            pyautogui.hotkey('win', 'down')
            time.sleep(0.2)
            pyautogui.hotkey('win', 'down')
            
            return f"Minimized {name}"

        except Exception as e:
            return f"Failed to minimize {name}: {e}"

    # --- Communication ---
    def send_whatsapp(self, contact, message):
        """Send WhatsApp message using Desktop App or Web"""
        logging.info(f"Sending WhatsApp to {contact}: {message}")
        
        try:
            # 1. Try to find WhatsApp Desktop App
            switch_res = self.switch_app("WhatsApp")
            
            if "Could not find" in switch_res:
                logging.info("WhatsApp desktop not found. Attempting to launch...")
                launch_res = self.open_app("WhatsApp")
                
                if "Could not find" in launch_res:
                    logging.info("WhatsApp desktop not installed. Opening WhatsApp Web...")
                    webbrowser.open("https://web.whatsapp.com")
                    time.sleep(10)
                else:
                    time.sleep(5)
            else:
                time.sleep(1)

            # 2. Search for contact
            pyautogui.hotkey('ctrl', 'f')
            time.sleep(1)
            
            pyautogui.write(contact)
            time.sleep(2)
            
            pyautogui.press('down')
            time.sleep(0.5)
            pyautogui.press('enter')
            time.sleep(1)
            
            # 3. Type message
            pyautogui.write(message)
            time.sleep(0.5)
            pyautogui.press('enter')
            
            return f"Sent WhatsApp message to {contact}."
        except Exception as e:
            return f"Failed to send WhatsApp: {e}"

    def app_search(self, app_name, query):
        """Search inside an application"""
        logging.info(f"Searching in {app_name}: {query}")
        try:
            switch_res = self.switch_app(app_name)
            if "Could not find" in switch_res:
                self.open_app(app_name)
                time.sleep(3)
            
            time.sleep(1)
            
            # Generic Ctrl+F
            pyautogui.hotkey('ctrl', 'f')
            time.sleep(0.5)
            
            pyautogui.write(query)
            time.sleep(0.5)
            pyautogui.press('enter')
            
            return f"Searched for '{query}' in {app_name}."
        except Exception as e:
            return f"Failed to search in {app_name}: {e}"

    # --- Code Execution ---
    def execute_code(self, code, language="python", filename=None):
        """Execute code with safety checks"""
        try:
            from pathlib import Path
            
            # Safety check - look for dangerous operations
            dangerous_patterns = ["rm -rf", "del /f", "format", "shutdown", "os.remove", "shutil.rmtree"]
            code_lower = code.lower()
            
            if any(pattern in code_lower for pattern in dangerous_patterns):
                return "[SAFETY_BLOCK] Code contains potentially destructive operations. Please review and confirm."
            
            # Create temp file if not provided
            if not filename:
                temp_dir = Path.home() / ".cypher" / "temp"
                temp_dir.mkdir(parents=True, exist_ok=True)
                filename = str(temp_dir / f"temp_exec.{language}")
            
            # Write code to file
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(code)
            
            # Execute based on language
            if language == "python":
                result = subprocess.run(
                    ["python", filename],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
            else:
                return f"Unsupported language: {language}"
            
            # Return output
            output = result.stdout if result.stdout else ""
            errors = result.stderr if result.stderr else ""
            
            response = f"Execution completed.\n"
            if output:
                response += f"Output:\n{output[:1000]}\n"
            if errors:
                response += f"Errors:\n{errors[:1000]}"
            
            return response
            
        except subprocess.TimeoutExpired:
            return "Execution timeout (30s limit exceeded)"
        except Exception as e:
            return f"Execution failed: {e}"
