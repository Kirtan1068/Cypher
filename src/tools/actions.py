import os
import sys
import logging
import asyncio
import webbrowser
import subprocess
import platform
import pyautogui
import psutil
try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None
import pyperclip
try:
    import pytesseract
except ImportError:
    pytesseract = None
from PIL import Image
from deep_translator import GoogleTranslator
from datetime import datetime
from pathlib import Path
import urllib.parse

# Sub-modules
from .web import WebController
from .email import EmailHandler
from .visualizer import Visualizer
from .vault import Vault
from .vm_manager import VMManager
from .security import SecurityGuardian
from .screen_analyzer import ScreenAnalyzer
from .app_automation import AppAutomation
from .system_actions import SystemActions
from .file_actions import FileActions
from .web_actions import WebActions
from .media_actions import MediaActions

# System Intelligence
try:
    from intelligence.knowledge_base import KnowledgeBase
    from os_platform.os_adapter import OSAdapter
    INTELLIGENCE_AVAILABLE = True
except ImportError:
    INTELLIGENCE_AVAILABLE = False
    logging.warning("System intelligence not available. Run: python src/init_intelligence.py")

logger = logging.getLogger("action-handler")

class ActionHandler:
    def __init__(self, notification_callback=None, mode_callback=None):
        # Core Controllers
        self.web = WebController()
        
        # Sub-Modules
        self.system = SystemActions()
        self.files = FileActions()
        self.web_actions = WebActions(self.web)
        self.media = MediaActions()
        
        # Legacy/Advanced Modules
        self.email = EmailHandler(self.web)
        self.visualizer = Visualizer()
        self.vault = Vault()
        self.vm_manager = VMManager()
        self.security = SecurityGuardian(self._security_callback)
        self.screen_analyzer = ScreenAnalyzer()
        self.app_automation = AppAutomation()
        
        self.notification_callback = notification_callback
        self.mode_callback = mode_callback
        
        # System Intelligence
        if INTELLIGENCE_AVAILABLE:
            self.knowledge_base = KnowledgeBase()
            self.os_adapter = OSAdapter.get_adapter()
            logging.info("System intelligence enabled")
        else:
            self.knowledge_base = None
            self.os_adapter = None
        
        # Vision (Injected later)
        self.vision = None
            
        # Configure Tesseract Path (Duplicate check, though MediaActions handles it too)
        self._setup_tesseract()

    def _setup_tesseract(self):
        if not pytesseract: return
        tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        else:
            tesseract_path_x86 = r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
            if os.path.exists(tesseract_path_x86):
                pytesseract.pytesseract.tesseract_cmd = tesseract_path_x86

    def _security_callback(self, message):
        """Handle security alarms"""
        logging.warning(f"SECURITY ALARM: {message}")
        if self.notification_callback:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(self.notification_callback(message))
                loop.close()
            except:
                pass

    async def execute(self, action, params):
        """Execute an action with the given parameters"""
        logger.info(f"Executing action: {action} with params: {params}")
        
        try:
            # --- System Actions ---
            if action == "shutdown_pc":
                return self.system.shutdown_pc(confirmed=params.get("confirmed", False))
            elif action == "restart_pc":
                return self.system.restart_pc(confirmed=params.get("confirmed", False))
            elif action == "sleep_pc":
                return self.system.sleep_pc()
            elif action == "lock_pc":
                return self.system.lock_pc()
            elif action == "cancel_shutdown":
                return self.system.cancel_shutdown()
            elif action == "system_info":
                return self.system.system_info()
            elif action == "get_battery_status":
                return self.system.get_battery_status()
            elif action == "set_brightness":
                return self.system.set_brightness(params.get("level"))
            elif action == "get_clipboard":
                return self.system.get_clipboard()
            
            # --- App Actions ---
            elif action == "open_app":
                return self.system.open_app(params.get("name") or params.get("app_name"))
            elif action == "close_app":
                return self.system.close_app(params.get("name") or params.get("app_name"))
            elif action == "switch_app":
                return self.system.switch_app(params.get("name") or params.get("app_name"))
            elif action == "minimize_app":
                return self.system.minimize_app(params.get("name") or params.get("app_name"))
            elif action == "app_search":
                return self.system.app_search(params.get("app_name"), params.get("query"))
            elif action == "send_whatsapp":
                return self.system.send_whatsapp(params.get("contact"), params.get("message"))
            
            # --- File Actions ---
            elif action == "open_file":
                return self.files.open_file(params.get("path") or params.get("file_path"))
            elif action == "create_file":
                return self.files.create_file(params.get("path") or params.get("file_path"), params.get("content"))
            elif action == "delete_file":
                return self.files.delete_file(params.get("path") or params.get("file_path"))
            elif action == "read_file":
                return self.files.read_file(params.get("path") or params.get("file_path"))
            elif action == "search_file":
                return self.files.search_file(params.get("filename"))
            elif action == "open_file_location":
                return self.files.open_file_location(params.get("filename") or params.get("path"))
            elif action == "copy_file_path":
                return self.files.copy_file_path(params.get("filename"))
            
            # --- Web Actions ---
            elif action == "google_search" or action == "search_web":
                return await self.web_actions.search_google(params.get("query"))
            elif action == "browse_url" or action == "web_browse":
                return await self.web.navigate(params.get("url"))
            elif action == "web_click":
                return await self.web.click(params.get("selector"))
            elif action == "web_type":
                return await self.web.type(params.get("selector"), params.get("text"))
            elif action == "web_read":
                return await self.web.read_page()
            elif action == "send_email":
                return await self.web_actions.send_email(
                    params.get("recipient"), 
                    params.get("subject"), 
                    params.get("body"), 
                    params.get("file_path")
                )
            
            # --- Media Actions ---
            elif action == "media_control":
                return self.media.media_control(params.get("command"))
            elif action == "take_screenshot" or action == "screenshot":
                return self.media.take_screenshot()
            elif action == "click_on_text":
                return self.media.click_on_text(params.get("text"), params.get("click_type", "left"))
            elif action == "select_text":
                return self.media.select_text(params.get("text"))
            elif action == "copy_text":
                return self.media.copy_text(params.get("text"))
            elif action == "move_cursor_to":
                return self.media.move_cursor_to(params.get("text"))
            
            # --- Other/Legacy Actions ---
            elif action == "visualize":
                # Run purely CPU-bound visualization in executor if needed, 
                # but pure python code might block event loop.
                # Assuming visualizer.generate is synchronous and somewhat improved.
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, lambda: self.visualizer.generate(params.get("topic"), params.get("viz_type")))
            
            elif action == "save_password":
                return self.vault.save_password(params.get("service"), params.get("password"))
            elif action == "fill_password":
                return self.system.switch_app(params.get("service")) + "\n" + self.system.get_clipboard() # Fallback logic or implementing fill in SystemActions?
                # Actually actions.py had fill_password. Ideally moved to SystemActions or just simple logic here.
                # Let's use the implementation from Vault + PyAutoGUI directly here or add to SystemActions.
                # actions.py:1785 implemented it. I didn't move it to SystemActions.
                # I'll implement it here using vault + pyautogui for now or add to SystemActions later.
                pwd = self.vault.get_password(params.get("service"))
                if pwd:
                    import time
                    time.sleep(1)
                    pyautogui.write(pwd)
                    return f"Filled password for {params.get('service')}"
                return f"No password found for {params.get('service')}"
                
            elif action == "generate_password":
                # Simple logic
                import random, string
                chars = string.ascii_letters + string.digits + "!@#$%^&*"
                pwd = "".join(random.choice(chars) for _ in range(params.get("length", 12)))
                return f"Generated: {pwd}"
            
            elif action == "change_voice":
                # This affects TTS which is outside ActionHandler (in Coordinator/Agent)
                # actions.py accessed self.coordinator. 
                # I don't see self.coordinator in my __init__. 
                # It might be injected later or I missed it.
                # Old actions.py didn't seem to have self.coordinator passed in __init__, 
                # so it must be set externally: agent.actions.coordinator = agent
                if hasattr(self, 'coordinator'):
                     if hasattr(self.coordinator, 'tts'):
                         return self.coordinator.tts.set_voice(params.get("name"))
                return "TTS System not accessible."
            
            elif action == "list_voices":
                if hasattr(self, 'coordinator'):
                     if hasattr(self.coordinator, 'tts'):
                         return f"Available Voices: {', '.join(self.coordinator.tts.get_voice_list())}"
                return "TTS System not accessible."

            elif action == "read_screen":
                # Restore quick OCR functionality
                result = await self.screen_analyzer.quick_ocr()
                return f"Screen Text:\n{result.get('result', '')[:2000]}"

            elif action == "analyze_screen" or action == "understand_screen":
                 # Fix method name mapping
                 return await self.screen_analyzer.analyze(task_type="general", question=params.get("query"))

            elif action == "execute_code":
                return self.system.execute_code(params.get("code"), params.get("language", "python"), params.get("filename"))

            else:
                logging.warning(f"Unknown action: {action}")
                return f"I don't know how to perform action: {action}"

        except Exception as e:
            logging.error(f"Action execution failed: {e}")
            return f"Action failed: {e}"
