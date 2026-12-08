import re
import logging
from typing import Dict, Optional, Tuple

class IntentClassifier:
    """
    Hybrid Router:
    Layer 1: Fast Regex (local)
    Layer 2: LLM (cloud/local API)
    """
    def __init__(self, llm_client):
        self.llm = llm_client
        
        # Layer 1 Patterns
        self.reflex_patterns = {
            r"(stop|quiet|silence|hush)": "system_stop",
            r"(lock|secure) (pc|computer)": "system_lock",
            r"volume (up|down|max|mute)": "system_volume",
            r"open (.+)": "app_open" 
        }
        
    def classify(self, text: str, context: Dict) -> Dict:
        """
        Determines the intent from text.
        Returns JSON intent: { "tool": "name", "args": {...}, "confidence": float }
        """
        # 1. Cleaner
        clean_text = self._sanitize(text)
        
        # 2. Layer 1: Reflex
        reflex = self._check_reflex(clean_text)
        if reflex:
            logging.info(f"Reflex triggered: {reflex}")
            return reflex
            
        # 3. Layer 2: Brain
        return self._query_brain(clean_text, context)

    def _sanitize(self, text: str) -> str:
        return text.lower().strip()

    def _check_reflex(self, text: str) -> Optional[Dict]:
        """Checks text against regex patterns."""
        for pattern, action in self.reflex_patterns.items():
            match = re.search(pattern, text)
            if match:
                return {
                    "tool": action,
                    "args": {"raw": text, "groups": match.groups()},
                    "confidence": 1.0, # Regex is absolute
                    "source": "reflex"
                }
        return None

    def _query_brain(self, text: str, context: Dict) -> Dict:
        """Sends prompt to LLM."""
        # prompt = f"Context: {context}\nUser: {text}\nOutput JSON..."
        # response = self.llm.generate(prompt)
        return {
            "tool": "unknown", # Placeholder
            "args": {},
            "confidence": 0.0,
            "source": "brain"
        }
