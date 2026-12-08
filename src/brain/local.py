import logging
from dataclasses import dataclass
from typing import Optional, Dict, Any

@dataclass
class ContextFrame:
    intent: Optional[str] = None
    target: Optional[str] = None
    action: Optional[str] = None
    last_response: Optional[str] = None
    pending_action: Optional[Dict[str, Any]] = None

class LocalBrain:
    """
    Layer 2: Local Reasoning Layer.
    Handles 'stickiness', context, and state-based decisions without Gemini.
    """
    def __init__(self, memory_system):
        self.memory = memory_system
        self.context = ContextFrame()
        self.logger = logging.getLogger("cypher.local_brain")

    def update_context(self, intent_name: str, target: Optional[str] = None, action: Optional[str] = None, pending: Optional[Dict[str, Any]] = None):
        """Update the context frame after an interaction."""
        if intent_name not in ["confirm_action", "deny_action"]:
            self.context.intent = intent_name
            if target and target.lower() not in ["it", "that", "this"]: 
                self.context.target = target
            if action: self.context.action = action
            self.context.pending_action = pending
        
    def reason(self, text: str, reflex_intent: Optional[Any] = None) -> Optional[Dict[str, Any]]:
        """
        Attempt to resolve intent locally using context.
        Returns a brain-like Result dict or None to defer to Layer 3.
        """
        text = text.lower().strip()
        
        # 1. Handle Confirmations (Yes/Do it)
        if reflex_intent and reflex_intent.action == "confirm_action":
            if self.context.pending_action:
                action = self.context.pending_action.get("action")
                params = self.context.pending_action.get("params", {})
                self.logger.info(f"Local Match: Execution of pending action '{action}' confirmed.")
                return {
                    "reply": "Executing as requested.",
                    "action": action,
                    "params": params,
                    "local": True
                }
            elif self.context.action:
                self.logger.info(f"Local Match: Repeating last action '{self.context.action}'.")
                return {
                    "reply": "Doing it again.",
                    "action": self.context.action,
                    "params": {"target": self.context.target} if self.context.target else {},
                    "local": True
                }

        # 2. Handle Pronoun Resolution ("it", "that")
        if any(word in text for word in [" it", " it ", " it.", " that", " that ", " that."]):
            if self.context.target:
                # If we have a target in context, we might be able to re-use it
                # Example: "Open Calculator" -> (Layer 1) -> Target: Calculator
                # Later: "Close it" -> (Layer 1) -> Close [target=it] 
                # Layer 2 swaps "it" for "Calculator".
                if reflex_intent and reflex_intent.params.get("target") in ["it", "that", "that."]:
                    reflex_intent.params["target"] = self.context.target
                    self.logger.info(f"Local Match: Resolved pronoun to '{self.context.target}'.")
                    return {
                        "reply": f"Processing {self.context.target}.",
                        "action": reflex_intent.action,
                        "params": reflex_intent.params,
                        "local": True
                    }

        # 3. Memory Shortcut (Future: Basic lookup of facts)
        # For now, if reflex didn't catch it and no local reasoning applies, defer to Gemini.
        
        return None
