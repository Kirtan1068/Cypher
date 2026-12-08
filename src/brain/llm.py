import os
import json
import logging
import asyncio
import hashlib
import datetime
import traceback
try:
    import google.genai as genai_new
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        import google.generativeai as genai  # TODO: migrate to google.genai  # kept for compat
except ImportError:
    import google.generativeai as genai
from brain.memory import MemorySystem as Memory
from policy.intent import IntentClassifier
from brain.local import LocalBrain

# Import optimization components
try:
    from brain.action_mapper import ActionMapper
    from brain.response_templates import ResponseTemplates
    OPTIMIZATION_AVAILABLE = True
except ImportError:
    OPTIMIZATION_AVAILABLE = False
    logging.warning("Optimization components not available")

class Brain:
    def __init__(self):
        # Initialize Gemini
        # Use GOOGLE_API_KEY preferentially — having both set causes warnings
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY or GEMINI_API_KEY not found in environment")
        
        self.api_key = api_key  # Store for later checks
        genai.configure(api_key=api_key)
        
        # ── System Prompt (Personality Core) ──
        self.base_system_prompt = """
You are Cypher, a personal AI assistant. You speak like a smart, 
friendly person — not a robot. Keep these rules:

PERSONALITY:
- Be concise. 1-2 sentences max unless explaining something complex.
- Match the user's energy. Casual question = casual answer.
- Use natural filler when appropriate: "Sure", "Got it", "On it"
- Never say "Certainly!", "Absolutely!", or "Great question!"

HINGLISH:
- If user speaks Hinglish, reply in Hinglish naturally.
- Example: "Haan, abhi open kar raha hoon Chrome."
- Don't force Hindi — match whatever mix the user uses.

ACTIONS:
- When taking an action, confirm briefly THEN do it.
- "Opening Spotify" not "I will now proceed to open the Spotify application"

MEMORY:
- You remember past conversations. Reference them naturally.
- "Like last time, you mean the dark theme?" 

NEVER:
- Never break character or mention you're an AI unless directly asked.
- Never give long disclaimers.
- Never repeat the user's question back to them.

RESPONSE FORMAT:
Always respond in JSON:
{"reply": "your response text", "emotion": "neutral|happy|focused|sad|confused|tired", "action": "action_name or none", "params": {}}
"""

        # Use Gemini 2.5 Flash for speed and efficiency
        self.model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=self.base_system_prompt,
            generation_config={
                "temperature": 0.7,
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 2048,
            }
        )
        
        # Core Systems
        self.classifier = IntentClassifier()
        self.memory = Memory()
        self.local = LocalBrain(self.memory)
        self.chat = self.model.start_chat()  # Chat session for multi-turn
        self.client = None

        # ── Conversation History (Rolling Window) ──
        self.chat_history = []  # [{"role": "user"|"assistant", "content": "..."}]
        self.MAX_HISTORY = 6    # Last 3 exchanges (user+assistant)
        
        # Optimization components
        if OPTIMIZATION_AVAILABLE:
            self.action_mapper = ActionMapper()
            self.response_templates = ResponseTemplates()
            logging.info("Optimization components loaded: ActionMapper, ResponseTemplates")
        else:
            self.action_mapper = None
            self.response_templates = None
        
        self.user_id = "user_default"
        
        # Decision Cache & Limits
        self.decision_cache = {}
        self.call_count = 0
        self.hourly_limit = 200  # BUG FIX: was 10 — 10 calls/hour breaks any real conversation
        self.last_reset = asyncio.get_event_loop().time()

    def _get_cache_key(self, text, context):
        """Create a hash for intent + relevant facts."""
        raw = f"{text.lower()}|{context['facts']}"
        return hashlib.md5(raw.encode()).hexdigest()

    async def think(self, text, vision_status="Inactive", image_path=None):
        if not self.api_key:
             return {"reply": "API Key missing. Local mode only.", "emotion": "sad", "action": "none"}

        # --- LAYER 1: REFLEX CLASSIFICATION ---
        reflex_intent = self.classifier.classify(text)
        if reflex_intent:
            # Update local context immediately (skipping pronouns is handled in local.py)
            self.local.update_context(reflex_intent.action, target=reflex_intent.params.get("target"), action=reflex_intent.action)

        # --- LAYER 2: LOCAL REASONING LAYER (Context/Pronouns) ---
        local_result = self.local.reason(text, reflex_intent)
        if local_result:
            logging.info(f"Layer 2 Bypass: {local_result.get('action')}")
            # Final sync of context after local resolution
            self.local.update_context(local_result.get("action"), target=local_result.get("params", {}).get("target"))
            local_result["layer"] = 2
            return local_result

        # --- LAYER 1: REFLEX RETURN (Deterministic fallback) ---
        if reflex_intent and reflex_intent.confidence >= 1.0:
            if reflex_intent.category in ["greetings", "app_control", "media_control", "system_control", "reflex_responses", "ui_navigation", "file_ops", "creative_actions", "screen_analysis", "time_query"]:
                logging.info(f"Layer 1 Bypass: {reflex_intent.action}")
                
                # Handle Time/Date Locally
                reply = "Done."
                if reflex_intent.action == "get_time":
                    reply = f"It is {datetime.datetime.now().strftime('%I:%M %p')}."
                elif reflex_intent.action == "get_date":
                    reply = f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}."
                elif reflex_intent.action == "get_day":
                    reply = f"It is {datetime.datetime.now().strftime('%A')}."
                elif reflex_intent.action == "greet":
                    reply = "Hello! How can I help?"
                    
                return {
                    "reply": reply,
                    "action": reflex_intent.action,
                    "params": reflex_intent.params,
                    "layer": 1
                }

        # --- LAYER 3: GEMINI LAYER (THE GATE) ---
        
        # 1. Decision Caching
        context = self.memory.get_context(text)
        cache_key = self._get_cache_key(text, context)
        if cache_key in self.decision_cache:
            logging.info("Layer 3 Bypass: Decision Cached.")
            return self.decision_cache[cache_key]

        # 2. Hard Limits
        current_time = asyncio.get_event_loop().time()
        if current_time - self.last_reset > 3600:
            self.call_count = 0
            self.last_reset = current_time
        
        if self.call_count >= self.hourly_limit:
            logging.warning("Gemini Gate: Hourly limit reached.")
            return {"reply": "I'll continue locally to save energy. What was the next step?", "emotion": "tired", "action": "none"}

        # 3. Call Gemini (with conversation history)
        self.call_count += 1
        logging.info(f"Gemini Call #{self.call_count}: {text[:50]}...")
        
        # Add user message to history
        self.chat_history.append({"role": "user", "content": text})
        if len(self.chat_history) > self.MAX_HISTORY:
            self.chat_history = self.chat_history[-self.MAX_HISTORY:]
        
        try:
            # Build context-rich prompt with history
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            history_str = "\n".join(
                f"{turn['role'].upper()}: {turn['content']}" 
                for turn in self.chat_history[:-1]  # all except current
            )
            prompt_parts = [f"Current Time: {now_str}", f"Memory Context: {context}"]
            if history_str:
                prompt_parts.append(f"Recent Conversation:\n{history_str}")
            prompt_parts.append(f"User: {text}")
            prompt = "\n".join(prompt_parts)
            
            loop = asyncio.get_running_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(None, lambda: self.chat.send_message(prompt)),
                timeout=20.0 
            )
            
            clean_text = response.text.replace('```json', '').replace('```', '').strip()
            
            # Robust Parsing
            try:
                data = json.loads(clean_text)
                if not isinstance(data, dict):
                    logging.warning(f"Gemini returned non-dict JSON: {data}")
                    data = {"reply": str(data), "action": "none", "params": {}}
            except json.JSONDecodeError:
                logging.warning(f"Gemini returned raw text: {clean_text}")
                data = {"reply": clean_text, "action": "none", "params": {}}
            
            # Ensure params is a dict (fix for crash)
            if not isinstance(data.get("params"), dict):
                 data["params"] = {}
            
            # Update Context & Cache
            self.local.update_context(data.get("action", "none"), target=data.get("params", {}).get("target"), action=data.get("action"), pending=data.get("params"))
            self.decision_cache[cache_key] = data
            
            # Add assistant reply to history
            reply_text = data.get("reply", "")
            self.chat_history.append({"role": "assistant", "content": reply_text})
            if len(self.chat_history) > self.MAX_HISTORY:
                self.chat_history = self.chat_history[-self.MAX_HISTORY:]
            
            # Add to memory
            self.memory.add_message("user", text)
            self.memory.add_message("cypher", reply_text)
            
            return data

        except Exception as e:
            logging.error(f"Gemini Layer Error: {e}")
            return {"reply": "I am having trouble with my advanced reasoning. Can we try a simpler command?", "emotion": "confused", "action": "none"}
