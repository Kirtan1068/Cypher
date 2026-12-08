import os
import logging
from typing import List, Dict, Any, Optional
from collections import deque
from mem0 import Memory

class MemorySystem:
    """
    Next-Gen Memory Manager using Mem0.
    - Tiered storage (Short-term, Vector, Graph) managed by Mem0.
    - User-centric memory.
    """
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(MemorySystem, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, user_id="user_default"):
        if self._initialized:
            return
        self._initialized = True
        self.user_id = user_id
        
        gemini_key = os.getenv("GEMINI_API_KEY")
        
        config = {
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "path": os.path.expanduser("~/.cypher/mem0_store_v2"),
                }
            },
            "llm": {
                "provider": "gemini",
                "config": {
                    "api_key": gemini_key,
                    "model": "gemini-2.5-flash",
                }
            },
            "embedder": {
                "provider": "gemini", 
                "config": {
                    "api_key": gemini_key,
                    "model": "models/text-embedding-005",
                    "embedding_dims": 768  # Match text-embedding-005 dimensions
                }
            }
        }
        
        import time
        max_init_retries = 3
        for attempt in range(max_init_retries):
            try:
                self.mem0 = Memory.from_config(config)
                logging.info(f"Mem0 Initialized for user: {self.user_id}")
                break
            except Exception as e:
                err_str = str(e).lower()
                if "dimension" in err_str or "shape" in err_str:
                    logging.warning(f"Mem0 Dimension Mismatch. Clearing {config['vector_store']['config']['path']}...")
                    import shutil
                    shutil.rmtree(config['vector_store']['config']['path'], ignore_errors=True)
                elif "locked" in err_str or "access" in err_str or "32" in err_str:
                    logging.warning(f"Mem0 Lock detected (init). Retry {attempt+1}/{max_init_retries}...")
                    time.sleep(1)
                else:
                    logging.error(f"Mem0 Init Error: {e}")
                    self.mem0 = None
                    break
        else:
            self.mem0 = None

        # Short-term buffer for immediate context (RAM)
        self.short_term = deque(maxlen=10)

    def add_message(self, speaker: str, content: str):
        """
        Adds interactions to Memory.
        Strategy:
        - User messages: Add to Mem0 (it extracts facts/preferences).
        - Bot messages: Add to Mem0 (context).
        """
        # 1. RAM Buffer
        self.short_term.append({"speaker": speaker, "text": content})
        
        # 2. Long Term (Mem0)
        # Only meaningful content to reduce noise
        if self.mem0 and len(content.split()) > 2:
            try:
                # We format it so Mem0 understands who said what
                self.mem0.add(f"{speaker}: {content}", user_id=self.user_id)
            except Exception as e:
                logging.error(f"Mem0 Add Failed: {e}")

    def remember_fact(self, key: str, value: str, source="user_stated"):
        """Explicitly stores a fact."""
        if self.mem0:
            self.mem0.add(f"Fact: {key} is {value}", user_id=self.user_id)
            logging.info(f"Mem0 Fact Stored: {key}={value}")

    def get_context(self, query: str) -> Dict[str, Any]:
        """
        Retrieves relevant context.
        """
        relevant_memories = []
        if self.mem0:
            try:
                # Search Mem0
                results = self.mem0.search(query, user_id=self.user_id)
                # results is usually a list of dicts
                relevant_memories = [r['memory'] for r in results if 'memory' in r]
            except Exception as e:
                logging.error(f"Mem0 Search Failed: {e}")

        return {
            "recent": list(self.short_term),
            "relevant": relevant_memories,
            "facts": [] # Mem0 handles facts implicitly in relevant memories
        }
