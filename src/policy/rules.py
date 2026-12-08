import logging
from .intent import Intent

class PolicyEngine:
    def __init__(self):
        pass

    def evaluate(self, intent: Intent):
        """
        Decides the execution path for a given Intent.
        Returns: ("ALLOW" | "CONFIRM" | "DENY" | "DEFER", reason)
        """
        if not intent:
            return "DEFER", "No intent detected"

        # 1. System Critical (Requires Auth/Confirm)
        if intent.action in ["shutdown_system", "restart_system"]:
            return "CONFIRM", "System critical action"

        # 2. App Control (Generally Safe, but check target)
        if intent.category == "app_control":
            # Prevent closing critical apps without confirmation?
            if intent.action == "close_app" and intent.params.get('target') in ["explorer", "windows"]:
                return "DENY", "Cannot close system shell"
            return "ALLOW", "Safe app control"

        # 3. Media (Always Safe)
        if intent.category == "media_control":
            return "ALLOW", "Safe media control"
            
        # 4. Web (Safe)
        if intent.category == "web_search":
            return "ALLOW", "Safe web search"

        return "DEFER", "Unknown intent type"
