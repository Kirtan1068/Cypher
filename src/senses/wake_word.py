
import os
import logging
import asyncio
import numpy as np
import collections

logger = logging.getLogger("wake-word")

class SimpleWakeWord:
    """
    A lightweight, heuristic-based wake word detector for 'Cypher'.
    It uses a combination of Energy detection and Phonetic Approximation
    (via pocketsphinx or vosk-small if available, otherwise Energy+Duration heuristic).
    
    Since user rejected Vosk/Porcupine installs, we will use a strict Energy Pattern Matcher
    followed by a very short Google STT confirmation (Two-Stage).
    
    Stage 1: Energy Pulse (VAD) matching "Cy-pher" (Two syllables)
    Stage 2: Quick Cloud Check
    """
    def __init__(self, sensitivity=0.5):
        self.sensitivity = sensitivity
        self.history = collections.deque(maxlen=20) # 20 frames context
        self.triggered = False
        
    def detect(self, audio_frame):
        # Placeholder for complex local logic.
        # For now, we rely on the VAD trigger in agent.py
        # which sends audio to Google.
        pass

class GoogleWakeWordValidator:
    """
    Stage 2: Verifies if the audio buffer actually contains 'Cypher'
    using the Free Google API.
    """
    @staticmethod
    def is_wake_word(text):
        triggers = [
            "cypher", "cipher", "saipher", "sypher", "cyber", 
            "hey cypher", "hi cypher", "ok cypher",
            "play cypher", "play cipher"
        ]
        return any(t in text.lower() for t in triggers)
