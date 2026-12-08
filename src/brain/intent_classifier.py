"""
Intent Classifier - Lightweight Pattern-Based Intent Detection
Classifies user intent using regex patterns and heuristics to bypass LLM for simple commands.
"""
import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass

logger = logging.getLogger("intent-classifier")

@dataclass
class Intent:
    """Represents a classified intent"""
    category: str
    action: str
    params: Dict[str, Any]
    confidence: float
    matched_pattern: str = ""

class IntentClassifier:
    """Lightweight intent classification using pattern matching"""
    
    def __init__(self):
        self.patterns = self._build_patterns()
    
    def _build_patterns(self) -> Dict[str, List[Dict[str, Any]]]:
        """Build intent patterns with regex and actions"""
        return {
            # System Control (Camera, Vision, Mic)
            "system_control": [
                {
                    "pattern": r"(turn|switch)\s+(on|off)\s+(the\s+)?(camera|vision)",
                    "action": lambda m: "start_vision" if m.group(2) == "on" else "stop_vision",
                    "params": lambda m: {},
                    "confidence": 0.95
                },
                {
                    "pattern": r"(start|stop|enable|disable)\s+(the\s+)?(camera|vision)",
                    "action": lambda m: "start_vision" if m.group(1) in ["start", "enable"] else "stop_vision",
                    "params": lambda m: {},
                    "confidence": 0.95
                },
            ],
            
            # App Control
            "app_control": [
                {
                    "pattern": r"(open|launch|start)\s+(the\s+)?(.+?)(?:\s+app)?$",
                    "action": lambda m: "open_app",
                    "params": lambda m: {"name": m.group(3).strip()},
                    "confidence": 0.90
                },
                {
                    "pattern": r"(close|quit|exit)\s+(the\s+)?(.+?)(?:\s+app)?$",
                    "action": lambda m: "close_app",
                    "params": lambda m: {"name": m.group(3).strip()},
                    "confidence": 0.90
                },
            ],
            
            # Media Control
            "media_control": [
                {
                    "pattern": r"(play|pause|stop)\s+(the\s+)?(music|media|song)?",
                    "action": lambda m: "media_control",
                    "params": lambda m: {"command": m.group(1)},
                    "confidence": 0.95
                },
                {
                    "pattern": r"(next|previous)\s+(track|song)",
                    "action": lambda m: "media_control",
                    "params": lambda m: {"command": "next" if m.group(1) == "next" else "previous"},
                    "confidence": 0.95
                },
                {
                    "pattern": r"volume\s+(up|down)",
                    "action": lambda m: "media_control",
                    "params": lambda m: {"command": f"volume_{m.group(1)}"},
                    "confidence": 0.95
                },
            ],
            
            # File Operations
            "file_operation": [
                {
                    "pattern": r"(find|search\s+for|locate)\s+(.+?)\s+files?",
                    "action": lambda m: "search_file",
                    "params": lambda m: {"filename": m.group(2).strip()},
                    "confidence": 0.85
                },
                {
                    "pattern": r"organize\s+(my\s+)?(.+?)(?:\s+folder)?",
                    "action": lambda m: "organize_files",
                    "params": lambda m: {"path": m.group(2).strip()},
                    "confidence": 0.85
                },
            ],
            
            # Time & Date Queries
            "time_query": [
                {
                    "pattern": r"what\s+(time|date)\s+is\s+it",
                    "action": lambda m: "get_time",
                    "params": lambda m: {"format": m.group(1)},
                    "confidence": 0.95
                },
                {
                    "pattern": r"(tell|show)\s+me\s+the\s+(time|date)",
                    "action": lambda m: "get_time",
                    "params": lambda m: {"format": m.group(2)},
                    "confidence": 0.95
                },
            ],
            
            # Greetings & Social
            "conversation": [
                {
                    "pattern": r"^(hello|hi|hey|greetings)(\s+cypher)?$",
                    "action": lambda m: "greeting",
                    "params": lambda m: {},
                    "confidence": 0.98
                },
                {
                    "pattern": r"(thank\s+you|thanks)(\s+cypher)?",
                    "action": lambda m: "acknowledgment",
                    "params": lambda m: {},
                    "confidence": 0.98
                },
                {
                    "pattern": r"how\s+are\s+you",
                    "action": lambda m: "status_query",
                    "params": lambda m: {},
                    "confidence": 0.98
                },
            ],
            
            # System Info
            "system_info": [
                {
                    "pattern": r"what\s+apps?\s+(do\s+i\s+have|are\s+installed)",
                    "action": lambda m: "list_apps",
                    "params": lambda m: {},
                    "confidence": 0.90
                },
                {
                    "pattern": r"(show|tell)\s+me\s+(my\s+)?(cpu|memory|disk)\s+(usage|info)",
                    "action": lambda m: "system_info",
                    "params": lambda m: {"type": m.group(3)},
                    "confidence": 0.90
                },
            ],
        }
    
    def classify(self, text: str, context: Dict[str, Any] = None) -> Optional[Intent]:
        """Classify user intent from text"""
        if not text:
            return None
        
        # Normalize text
        text_clean = text.lower().strip()
        
        # Remove wake words
        wake_words = ["cypher", "hey cypher", "hi cypher", "hello cypher"]
        for wake in wake_words:
            if text_clean.startswith(wake):
                text_clean = text_clean[len(wake):].strip()
        
        # Try to match patterns
        for category, pattern_list in self.patterns.items():
            for pattern_config in pattern_list:
                match = re.search(pattern_config["pattern"], text_clean, re.IGNORECASE)
                
                if match:
                    try:
                        action = pattern_config["action"](match)
                        params = pattern_config["params"](match)
                        confidence = pattern_config["confidence"]
                        
                        # Context-based confidence adjustment
                        if context:
                            confidence = self._adjust_confidence(confidence, context, category)
                        
                        intent = Intent(
                            category=category,
                            action=action,
                            params=params,
                            confidence=confidence,
                            matched_pattern=pattern_config["pattern"]
                        )
                        
                        logger.info(f"Intent classified: {category}/{action} (confidence: {confidence:.2f})")
                        return intent
                    
                    except Exception as e:
                        logger.error(f"Error extracting intent from pattern: {e}")
                        continue
        
        # No pattern matched
        logger.debug(f"No intent pattern matched for: '{text_clean}'")
        return None
    
    def _adjust_confidence(self, base_confidence: float, context: Dict[str, Any], category: str) -> float:
        """Adjust confidence based on context"""
        confidence = base_confidence
        
        # Boost confidence if activity matches intent category
        activity = context.get("activity", "")
        
        if category == "media_control" and activity == "media_consumption":
            confidence = min(1.0, confidence + 0.05)
        elif category == "app_control" and activity in ["coding", "browsing"]:
            confidence = min(1.0, confidence + 0.03)
        
        return confidence
    
    def get_supported_intents(self) -> List[str]:
        """Get list of supported intent categories"""
        return list(self.patterns.keys())
    
    def add_custom_pattern(self, category: str, pattern: str, action_fn, params_fn, confidence: float = 0.85):
        """Add a custom pattern at runtime"""
        if category not in self.patterns:
            self.patterns[category] = []
        
        self.patterns[category].append({
            "pattern": pattern,
            "action": action_fn,
            "params": params_fn,
            "confidence": confidence
        })
        
        logger.info(f"Added custom pattern to {category}: {pattern}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    classifier = IntentClassifier()
    
    # Test cases
    test_cases = [
        "turn off the camera",
        "open chrome",
        "play music",
        "find python files",
        "what time is it",
        "hello",
        "organize my downloads"
    ]
    
    for test in test_cases:
        intent = classifier.classify(test)
        if intent:
            print(f"'{test}' → {intent.category}/{intent.action} ({intent.confidence:.2f})")
        else:
            print(f"'{test}' → No match (needs LLM)")
