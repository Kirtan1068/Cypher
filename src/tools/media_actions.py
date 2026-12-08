import os
import sys
import logging
import pyautogui
from datetime import datetime
try:
    import pytesseract
    from PIL import Image
except ImportError:
    pytesseract = None

logger = logging.getLogger("media-actions")

class MediaActions:
    def __init__(self):
        # Configure Tesseract if needed (best effort)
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

    def media_control(self, command):
        """Control media playback (Play, Pause, Volume, etc.)"""
        command = command.lower().strip()
        try:
            if command in ["play", "pause", "play_pause", "resume"]:
                pyautogui.press("playpause")
            elif command in ["next", "next_track", "skip"]:
                pyautogui.press("nexttrack")
            elif command in ["previous", "prev", "previous_track", "back"]:
                pyautogui.press("prevtrack")
            elif command in ["stop", "stop_media"]:
                pyautogui.press("stopmedia")
            elif command in ["volume_up", "louder"]:
                pyautogui.press("volumeup")
            elif command in ["volume_down", "quieter"]:
                pyautogui.press("volumedown")
            elif command in ["mute", "unmute"]:
                pyautogui.press("volumemute")
            else:
                 return f"Unknown media command: {command}"
            return f"Media command executed: {command}"
        except Exception as e:
            return f"Media control failed: {e}"

    def take_screenshot(self):
        """Take a screenshot and save to Pictures"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            save_dir = os.path.expanduser("~/Pictures")
            os.makedirs(save_dir, exist_ok=True)
            path = os.path.join(save_dir, filename)
            pyautogui.screenshot(path)
            return f"Screenshot saved to {path}"
        except Exception as e:
            return f"Screenshot failed: {e}"

    # --- Visual Mouse Control ---
    def click_on_text(self, text, click_type="left"):
        """
        Find text on screen using OCR and click on it.
        click_type: "left", "right", or "double"
        """
        if not pytesseract: return "OCR library (pytesseract) not available."
        try:
            # Take screenshot
            screenshot = pyautogui.screenshot()
            
            # Get OCR data with bounding boxes
            ocr_data = pytesseract.image_to_data(screenshot, output_type=pytesseract.Output.DICT)
            
            # Find the text
            text_lower = text.lower()
            found = False
            
            for i, word in enumerate(ocr_data['text']):
                if word.lower() == text_lower or text_lower in word.lower():
                    # Get bounding box
                    x = ocr_data['left'][i]
                    y = ocr_data['top'][i]
                    w = ocr_data['width'][i]
                    h = ocr_data['height'][i]
                    
                    # Click center of the text
                    center_x = x + w // 2
                    center_y = y + h // 2
                    
                    pyautogui.moveTo(center_x, center_y, duration=0.3)
                    
                    if click_type == "right":
                        pyautogui.rightClick()
                    elif click_type == "double":
                        pyautogui.doubleClick()
                    else:  # left
                        pyautogui.click()
                    
                    found = True
                    return f"Clicked on '{text}' at ({center_x}, {center_y})"
            
            return f"Could not find '{text}' on screen"
                
        except Exception as e:
            return f"Click failed: {e}"
    
    def select_text(self, text):
        """Select text on screen by triple-clicking on it"""
        try:
            # Find and triple-click to select
            result = self.click_on_text(text, click_type="left")
            if "Clicked" in result:
                pyautogui.tripleClick()  # Select entire line/paragraph
                return f"Selected text containing '{text}'"
            return result
        except Exception as e:
            return f"Select failed: {e}"
    
    def copy_text(self, text):
        """Find text on screen, select it, and copy to clipboard"""
        try:
            import pyperclip
            # Select the text
            select_result = self.select_text(text)
            if "Selected" in select_result:
                # Copy to clipboard
                pyautogui.hotkey('ctrl', 'c')
                import time
                time.sleep(0.3)  # Wait for clipboard
                copied = pyperclip.paste()
                return f"Copied: {copied[:100]}..."  # Show first 100 chars
            return select_result
        except Exception as e:
            return f"Copy failed: {e}"
    
    def move_cursor_to(self, text):
        """Move mouse cursor to specific text on screen"""
        if not pytesseract: return "OCR library not available."
        try:
            screenshot = pyautogui.screenshot()
            ocr_data = pytesseract.image_to_data(screenshot, output_type=pytesseract.Output.DICT)
            
            text_lower = text.lower()
            for i, word in enumerate(ocr_data['text']):
                if word.lower() == text_lower or text_lower in word.lower():
                    x = ocr_data['left'][i]
                    y = ocr_data['top'][i]
                    w = ocr_data['width'][i]
                    h = ocr_data['height'][i]
                    
                    center_x = x + w // 2
                    center_y = y + h // 2
                    
                    pyautogui.moveTo(center_x, center_y, duration=0.5)
                    return f"Moved cursor to '{text}' at ({center_x}, {center_y})"
            
            return f"Could not find '{text}' on screen"
        except Exception as e:
            return f"Move cursor failed: {e}"
