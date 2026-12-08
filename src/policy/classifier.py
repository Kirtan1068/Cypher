import re
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field
from .intent import IntentCategory, SpecificIntent

@dataclass
class ClassifiedIntent:
    category: IntentCategory
    specific_intent: Optional[SpecificIntent]
    confidence: float
    params: Dict[str, str] = field(default_factory=dict)

class IntentClassifier:
    def __init__(self):
        # Compile regex patterns once for performance
        self._patterns = self._build_patterns()

    def classify(self, text: str, context: Optional[Dict] = None) -> ClassifiedIntent:
        """
        Deterministically classifies text into an intent.
        Returns result with 0.0 confidence if no match found.
        """
        text = text.lower().strip()
        
        # 1. Proactive/Internal Checks (Non-text)
        if context and context.get("type") == "event":
            return self._classify_event(context)

        # 2. Text Regex Matching
        for intent_cat, specific, pattern, score_func in self._patterns:
            match = pattern.search(text)
            if match:
                # Extract named groups as parameters
                params = match.groupdict()
                
                # Dynamic scoring (e.g., penalty for very short "app names")
                confidence = score_func(match, params)
                
                return ClassifiedIntent(
                    category=intent_cat,
                    specific_intent=specific,
                    confidence=confidence,
                    params=params
                )

        # 3. Fallback
        return ClassifiedIntent(
            category=IntentCategory.UNKNOWN,
            specific_intent=None,
            confidence=0.0
        )

    def _classify_event(self, context: Dict) -> ClassifiedIntent:
        """Handle internal system events."""
        event_name = context.get("name")
        if event_name == "high_cpu":
            return ClassifiedIntent(IntentCategory.PROACTIVE_TRIGGER, None, 1.0)
        return ClassifiedIntent(IntentCategory.UNKNOWN, None, 0.0)

    def _build_patterns(self) -> List[Tuple]:
        """
        Returns a priority list of (Category, SpecificIntent, Regex, ScoreFunction).
        Order matters: Top checks run first.
        """
        patterns = []

        # --- SYSTEM CONTROL (Strict, High Confidence) ---
        patterns.append((
            IntentCategory.SYSTEM_CONTROL, SpecificIntent.MUTE,
            re.compile(r"^(mute|silence)( system| pc)?$"),
            lambda m, p: 1.0
        ))
        patterns.append((
            IntentCategory.SYSTEM_CONTROL, SpecificIntent.SHUTDOWN,
            re.compile(r"^shutdown( pc| system)?$"),
            lambda m, p: 1.0
        ))

        # --- APP CONTROL (Slot Filling) ---
        patterns.append((
            IntentCategory.APP_CONTROL, SpecificIntent.OPEN_APP,
            re.compile(r"^(open|start|launch) (?P<app>.+)$"),
            lambda m, p: 0.9 if len(p.get("app", "")) > 1 else 0.5
        ))
        
        patterns.append((
            IntentCategory.APP_CONTROL, SpecificIntent.CLOSE_APP,
            re.compile(r"^(close|kill|quit) (?P<app>.+)$"),
            lambda m, p: 0.9 if len(p.get("app", "")) > 1 else 0.5
        ))

        # --- INFO (Keywords) ---
        patterns.append((
            IntentCategory.INFORMATION, SpecificIntent.GET_TIME,
            re.compile(r"^(what time|current time)"),
            lambda m, p: 0.9
        ))

        # --- CONVERSATION (Catch-all for greetings) ---
        patterns.append((
            IntentCategory.CONVERSATION, None,
            re.compile(r"^(hello|hi|hey|greetings) cypher$"),
            lambda m, p: 0.8
        ))

        return patterns
