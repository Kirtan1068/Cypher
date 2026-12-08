import asyncio
import logging
import os
from playwright.async_api import async_playwright

class WebController:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.page = None

    async def start(self):
        if self.page and not self.page.is_closed(): return
        try:
            self.playwright = await async_playwright().start()
            
            # Use a persistent context to save login sessions (cookies, local storage)
            # Use stable APPDATA path so Dev and Dist share the same login
            from pathlib import Path
            app_data = Path.home() / "AppData" / "Roaming" / "Cypher"
            user_data_dir = str(app_data / "browser_data")
            
            if not os.path.exists(user_data_dir):
                os.makedirs(user_data_dir)
                
            # Attempt 1: Try to find a valid executable path for Persistent Context
            # Default to None, which lets Playwright look for bundled. 
            # If bundled is missing (PyInstaller), we MUST find system browser.
            
            executable_path = None
            
            # Helper to find system chrome/edge
            def find_browser():
                paths = [
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                ]
                for p in paths:
                    if os.path.exists(p):
                        return p
                return None

            # Always try system browser first for persistent context in frozen app
            # This avoids the "Executable doesn't exist" error in dist folder
            import sys
            if getattr(sys, 'frozen', False):
                executable_path = find_browser()
                if not executable_path:
                    logging.warning("No system browser found. Playwright might fail.")

            try:
                # Attempt 1: Persistent Context (User Profile)
                logging.info(f"Launching persistent context with exe: {executable_path}")
                self.context = await self.playwright.chromium.launch_persistent_context(
                    user_data_dir,
                    executable_path=executable_path, # Explicitly use system browser if frozen
                    channel="chrome" if not executable_path else None, # Use channel if letting playwright decide
                    headless=False,
                    args=[
                        "--start-maximized", 
                        "--ignore-certificate-errors",
                        "--disable-blink-features=AutomationControlled",
                        "--disable-infobars"
                    ],
                    ignore_default_args=["--enable-automation"],
                    no_viewport=True
                )
                logging.info(f"Browser started with persistent profile: {user_data_dir}")
            except Exception as e:
                logging.warning(f"Persistent context failed: {e}. Trying generic launch...")

                # Attempt 3: System Chrome (Non-persistent)
                try:
                    self.browser = await self.playwright.chromium.launch(
                        channel="chrome",
                        headless=False,
                        args=["--start-maximized"]
                    )
                    logging.info("Browser started using System Chrome.")
                except Exception as e3:
                    logging.warning(f"Chrome failed: {e3}. Trying System Edge...")

                    # Attempt 4: System Edge
                    try:
                        self.browser = await self.playwright.chromium.launch(
                            channel="msedge",
                            headless=False,
                            args=["--start-maximized"]
                        )
                        logging.info("Browser started using System Edge.")
                    except Exception as e4:
                        logging.warning(f"Edge failed: {e4}. Trying bundled Chromium...")
                        
                        # Attempt 5: Bundled Chromium (Last Resort)
                        self.browser = await self.playwright.chromium.launch(
                            headless=False,
                            args=["--start-maximized"]
                        )
                        logging.info("Browser started using bundled Chromium.")

                self.context = await self.browser.new_context(no_viewport=True)
            
            pages = self.context.pages
            if pages:
                self.page = pages[0]
            else:
                self.page = await self.context.new_page()
                
        except Exception as e:
            logging.error(f"CRITICAL: Failed to start browser: {e}")
            await self.close()
            # Re-raise so the caller knows it failed
            raise e

    async def _ensure_page(self):
        if not self.page or self.page.is_closed():
            logging.warning("Page/Browser was closed. Restarting...")
            await self.close()
            await self.start()

    async def navigate(self, url):
        await self._ensure_page()
        if not url.startswith("http"): url = "https://" + url
        try:
            await self.page.goto(url)
            return f"Navigated to {url}"
        except Exception as e:
            logging.error(f"Navigation error: {e}")
            # Retry once if it looks like a crash
            if "closed" in str(e).lower():
                await self.close()
                await self._ensure_page()
                try:
                    await self.page.goto(url)
                    return f"Navigated to {url} (after restart)"
                except Exception as retry_e:
                    return f"Navigation failed retry: {retry_e}"
            return f"Navigation failed: {e}"

    async def click(self, target):
        await self._ensure_page()
        try:
            # Try generic selector first, then text
            try:
                await self.page.click(target, timeout=2000)
            except:
                # Try finding by text
                await self.page.get_by_text(target, exact=False).first.click(timeout=2000)
            return f"Clicked {target}"
        except Exception as e:
             if "closed" in str(e).lower():
                return "Browser was closed. Please try again."
             return f"Click failed: {e}"

    async def type(self, target, text):
        await self._ensure_page()
        try:
             # Try generic selector first, then placeholder
            try:
                await self.page.fill(target, text, timeout=2000)
            except:
                await self.page.get_by_placeholder(target, exact=False).first.fill(text, timeout=2000)
            return f"Typed '{text}' into {target}"
        except Exception as e:
            if "closed" in str(e).lower():
                return "Browser was closed. Please try again."
            return f"Typing failed: {e}"

    async def read_content(self):
        await self._ensure_page()
        try:
            text = await self.page.inner_text("body")
            return text[:2000] # Limit context
        except Exception as e:
            if "closed" in str(e).lower():
                return "Browser was closed. Please try again."
            return f"Reading failed: {e}"

    async def close(self):
        try:
            if self.context: await self.context.close()
            if self.browser: await self.browser.close()
            if self.playwright: 
                await self.playwright.stop()
        except Exception as e:
            # Ignore broken pipe and other cleanup errors
            logging.debug(f"Playwright cleanup error (ignored): {e}")
        finally:
            self.playwright = None
            self.browser = None
            self.context = None # Ensure context is also reset
        self.page = None
        return "Browser closed."
