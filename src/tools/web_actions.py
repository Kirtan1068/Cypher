import os
import sys
import logging
import asyncio
from typing import Optional

logger = logging.getLogger("web-actions")

class WebActions:
    def __init__(self, web_controller):
        self.web = web_controller

    async def search_google(self, query):
        """Search Google via Playwright"""
        url = f"https://www.google.com/search?q={query}"
        return await self.web.navigate(url)

    async def send_email(self, recipient, subject, body, file_path=None):
        """Send email via Gmail (Web Automation)"""
        try:
            # Navigate to Gmail
            nav_result = await self.web.navigate("https://mail.google.com")
            if "failed" in nav_result.lower(): return f"Email Error: {nav_result}"
            
            if not self.web.page: return "Email Error: Browser failed to initialize."
            
            # Click Compose
            try:
                # Try generic selector first
                await self.web.page.click("div[text='Compose']", timeout=60000) # Wait for login
            except:
                 # Fallback for Compose button (by text)
                await self.web.page.get_by_text("Compose").click(timeout=5000)
            
            # Fill Recipient
            await self.web.page.fill("input[aria-label='To recipients']", recipient)
            await self.web.page.keyboard.press("Enter")
            
            # Fill Subject
            await self.web.page.fill("input[name='subjectbox']", subject)
            
            # Fill Body
            await self.web.page.fill("div[aria-label='Message Body']", body)
            
            # Attach File
            if file_path and os.path.exists(file_path):
                async with self.web.page.expect_file_chooser() as fc_info:
                    await self.web.page.click("div[aria-label='Attach files']")
                file_chooser = await fc_info.value
                await file_chooser.set_files(file_path)
                await asyncio.sleep(5) # Wait for upload
            
            # Send (Ctrl+Enter is reliable)
            await self.web.page.keyboard.press("Control+Enter")
            
            return f"Sent email to {recipient}"
        except Exception as e:
            # Fallback: Try generic selectors if Gmail changed
            try:
                # Compose button often has a plus icon or "Compose" text
                await self.web.page.get_by_text("Compose").click()
                await self.web.page.get_by_label("To").fill(recipient)
                await self.web.page.get_by_placeholder("Subject").fill(subject)
                await self.web.page.get_by_role("textbox").fill(body)
                await self.web.page.keyboard.press("Control+Enter")
                return f"Sent email to {recipient} (Fallback)"
            except Exception as e2:
                return f"Email Error: {e}. (Ensure you are logged in)"
