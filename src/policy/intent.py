import re
import logging
from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class Intent:
    category: str
    action: str
    confidence: float
    params: Dict[str, Any]
    source_text: str

class IntentClassifier:
    """
    Deterministic Intent Classifier.
    Bypasses the LLM for common, well-defined commands to ensure 
    low latency and high reliability.
    """
    def __init__(self):
        # Compiled Regex Patterns for Speed
        self.patterns = {
            "greetings": [
                (r"^(hello|hi|hey|yo|greetings|namaste)$", "greet"),
                (r"^(hello|hi|hey|yo) (cypher|cipher)$", "greet"),
                (r"^(cypher|cipher)$", "greet"),
            ],
            "app_control": [
                (r"^open ([\w\s]{1,25})$", "open_app"), # Limit length to stop capturing full sentences
                (r"^close ([\w\s]{1,25})$", "close_app"),
                (r"^start ([\w\s]{1,25})$", "open_app"),
                (r"^kill ([\w\s]{1,25})$", "close_app"),
            ],
            "media_control": [
                (r"pause", "pause_media"),
                (r"play", "play_media"),
                (r"resume", "play_media"),
                (r"stop music", "stop_media"),
                (r"next song", "next_track"),
                (r"mute", "mute_volume"),
                (r"unmute", "unmute_volume"),
                (r"volume (up|down)", "volume_control"), # Group and capture
                (r"volume to (\d+)", "volume_set"),
                (r"set volume to (\d+)", "volume_set"),
            ],
            "system_control": [
                (r"shutdown", "shutdown_system"),
                (r"restart", "restart_system"),
                (r"lock screen", "lock_screen"),
                (r"logs", "show_logs"),
                (r"status", "system_status"),
                (r"brightness (up|down)", "brightness_control"),
                (r"set brightness to (\d+)", "brightness_set"),
                (r"stop", "cancel_action"),
                (r"cancel", "cancel_action"),
                (r"abort", "cancel_action"),
            ],
            "reflex_responses": [
                (r"^(yes|yeah|sure|do it|ok|okay|yup)$", "confirm_action"),
                (r"^(no|nope|nah|cancel that|stop)$", "deny_action"),
                (r"^(repeat|redo|undo)$", "history_action"),
            ],
            "ui_navigation": [
                (r"^scroll (down|up)$", "scroll"),
                (r"^page (down|up)$", "scroll"),
                (r"switch to ([\w\s]{1,25})", "switch_app"),
                (r"open ([\w\s]{1,25})", "open_app"),
                (r"close ([\w\s]{1,25})", "close_app"),
            ],
            "web_search": [
                (r"search for (.*)", "search_google"),
                (r"google (.*)", "search_google"),
            ],
            "vision_control": [
                (r"learn (?:my )?face as (.*)", "learn_face"),
                (r"recognize me", "start_vision"),
                (r"start camera", "start_vision"),
                (r"stop camera", "stop_vision"),
                (r"what is on (?:my )?screen", "understand_screen"),
            ],
            "creative_actions": [
                (r"(?:generat(?:e|or|ed)|create|make|draw) (?:an? )?image (?:of )?(.+)", "generate_image"),
            ],
            "file_ops": [
                (r"^open (?:the )?file (.*)$", "open_file"),
                (r"^search (?:for )?(?:the )?file (.*)$", "search_file"),
                (r"^find file (.*)$", "search_file"),
            ],
            "screen_analysis": [
                (r"(?:read|analyze|what'?s (?:on )?(?:my )?screen)", "analyze_screen"),
                (r"translate (?:the )?screen(?: to (.*))?", "translate_screen"),
                (r"translate this(?: to (.*))?", "translate_screen"),
                (r"summarize (?:the )?screen", "summarize_screen"),
                (r"summarize this", "summarize_screen"),
                (r"explain (?:the )?screen", "explain_screen"),
                (r"explain this", "explain_screen"),
                (r"what (?:is|does) this (?:mean|do)", "explain_screen"),
                (r"generate code from (?:the )?screen", "generate_code_from_screen"),
                (r"generate code from this", "generate_code_from_screen"),
                (r"fix (?:this|the) (?:code )?error", "fix_code_error"),
                (r"what'?s wrong with this code", "fix_code_error"),
                (r"debug (?:this|the screen)", "fix_code_error"),
            ],
            "time_query": [
                (r"what time is it", "get_time"),
                (r"what's the time", "get_time"),
                (r"current time", "get_time"),
                (r"what is the date", "get_date"),
                (r"what's the date", "get_date"),
                (r"what day is it", "get_day"),
                (r"current date", "get_date"),
            ]
        }
        
    def _add_greetings(self):
        """Add common greetings to patterns."""
        self.patterns["greetings"] = [
            (r"^(hello|hi|hey|greetings|morning|evening|namaste)$", "greet"),
            (r"^(hello|hi|hey|yo) (cypher|cipher)$", "greet"),
            (r"^(cypher|cipher) (hello|hi|hey)$", "greet"),
        ]

    def classify(self, text: str) -> Optional[Intent]:
        text = text.lower().strip()
        
        # 1. Iterate through categories
        for category, patterns in self.patterns.items():
            for pattern, action_key in patterns:
                match = re.search(pattern, text)
                if match:
                    params = {}
                    if match.groups():
                        # If more than one group, take the last one as target usually
                        # but for volume/brightness we want specifically
                        if "volume" in action_key or "brightness" in action_key:
                             params['value'] = match.group(1).strip()
                        else:
                             params['target'] = match.group(match.lastindex).strip()
                    
                    logging.info(f"Reflex Match: {category}.{action_key}")
                    return Intent(
                        category=category,
                        action=action_key,
                        confidence=1.0, 
                        params=params,
                        source_text=text
                    )
        
        return None
