import time
import threading
import logging
import ctypes
from ctypes import wintypes
import pyperclip

class Monitor:
    def __init__(self, callback):
        self.callback = callback
        self.running = False
        self.last_window_title = ""
        self.last_clipboard = ""
        self.user32 = ctypes.windll.user32
        self.kernel32 = ctypes.windll.kernel32
        
        # Proactive Helper State
        self.window_history = []
        self.last_stuck_alert = 0

    def get_active_window_title(self):
        try:
            hwnd = self.user32.GetForegroundWindow()
            length = self.user32.GetWindowTextLengthW(hwnd)
            buff = ctypes.create_unicode_buffer(length + 1)
            self.user32.GetWindowTextW(hwnd, buff, length + 1)
            return buff.value
        except Exception:
            return ""

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self.loop)
        self.thread.daemon = True
        self.thread.start()
        logging.info("Monitor started.")

    def stop(self):
        self.running = False

    def loop(self):
        while self.running:
            try:
                title = self.get_active_window_title()
                if title and title != self.last_window_title:
                    # Filter out Cypher itself
                    if "Cypher" not in title:
                        logging.info(f"Active Window Changed: {title}")
                        self.last_window_title = title
                        # Notify Coordinator
                        self.last_window_title = title
                        # Notify Coordinator
                        self.callback("window_change", title)
                        
                        # Proactive: Track history for "Stuck" detection
                        now = time.time()
                        self.window_history.append((title, now))
                        
                        # Clean old history (> 60s)
                        self.window_history = [x for x in self.window_history if now - x[1] < 60]
                        
                        # Detect rapid switching (Stuck Loop)
                        # If > 6 switches in 60s between same apps
                        if len(self.window_history) > 6:
                            # Check if we are cycling between 2-3 apps
                            unique_apps = set([x[0] for x in self.window_history])
                            if len(unique_apps) <= 3:
                                # We are looping. Check cooldown (5 mins)
                                if now - self.last_stuck_alert > 300:
                                    logging.info("Proactive: User seems stuck (rapid switching).")
                                    self.last_stuck_alert = now
                                    self.callback("user_stuck", list(unique_apps))
                
                # Check Clipboard
                try:
                    clipboard_content = pyperclip.paste()
                    if clipboard_content and clipboard_content != self.last_clipboard:
                        self.last_clipboard = clipboard_content
                        # Only notify if content is interesting (Code, URL, Error)
                        # Actually, let Coordinator decide. Just send event.
                        # Limit size to avoid freezing
                        if len(clipboard_content) < 5000:
                             self.callback("clipboard_change", clipboard_content)
                except:
                    pass

                time.sleep(2) # Check every 2 seconds
            except Exception as e:
                logging.error(f"Monitor Error: {e}")
                time.sleep(5)
