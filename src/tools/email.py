import logging
import asyncio
from .web import WebController

class EmailHandler:
    def __init__(self, web_controller: WebController):
        self.web = web_controller

    async def check_emails(self):
        """
        Checks Gmail for recent emails.
        Returns a summary string of emails or a status message.
        """
        try:
            # Ensure browser is running
            await self.web.start()
            
            # Navigate to Gmail
            logging.info("Checking Gmail...")
            await self.web.page.goto("https://mail.google.com/mail/u/0/#inbox")
            
            # Wait for load (either Inbox or Login)
            try:
                # Check for Inbox specific element (e.g. "Primary" tab or table rows)
                # "table[role='grid']" is the main email list
                await self.web.page.wait_for_selector("table[role='grid']", timeout=10000)
            except:
                # If timeout, check if we are on login page
                url = self.web.page.url
                if "signin" in url or "accounts.google.com" in url:
                    return "Not logged in. Please say 'Login to Google' first."
                return "Could not load Gmail inbox. (Timeout)"

            # Scrape Emails
            # Gmail structure is complex. We look for rows in the grid.
            # tr.zA is a common class for email rows (zE is unread, yO is read)
            emails = []
            rows = await self.web.page.query_selector_all("tr.zA")
            
            for i, row in enumerate(rows[:10]): # Check top 10
                try:
                    # Sender
                    sender_el = await row.query_selector(".yX.xY .yW span") # This selector varies, trying generic
                    if not sender_el: sender_el = await row.query_selector(".zF") # Fallback
                    sender = await sender_el.inner_text() if sender_el else "Unknown"
                    
                    # Subject & Snippet
                    # The subject is usually in a span with id starting with ":..." or class bog
                    subject_el = await row.query_selector(".bog")
                    subject = await subject_el.inner_text() if subject_el else "No Subject"
                    
                    # Snippet (the grey text)
                    snippet_el = await row.query_selector(".y2")
                    snippet = await snippet_el.inner_text() if snippet_el else ""
                    
                    # Is Unread? (Class zE = Unread, yO = Read)
                    class_attr = await row.get_attribute("class")
                    is_unread = "zE" in class_attr
                    
                    emails.append({
                        "sender": sender,
                        "subject": subject,
                        "snippet": snippet.replace("-", "").strip(),
                        "unread": is_unread
                    })
                except Exception as e:
                    logging.warning(f"Error parsing email row {i}: {e}")
                    continue
            
            if not emails:
                return "Inbox is empty or could not be parsed."

            # Format for LLM
            summary = "Recent Emails:\n"
            for e in emails:
                status = "[UNREAD]" if e['unread'] else "[READ]"
                summary += f"{status} From: {e['sender']} | Subject: {e['subject']} | Snippet: {e['snippet'][:50]}...\n"
            
            return summary

        except Exception as e:
            logging.error(f"Check Email Error: {e}")
            return f"Failed to check emails: {e}"

    async def login_google(self):
        """
        Opens Google Login page for the user to sign in.
        """
        try:
            await self.web.start()
            await self.web.page.goto("https://accounts.google.com/signin")
            return "Opened Google Login page. Please sign in in the browser window."
        except Exception as e:
            return f"Failed to open login: {e}"
