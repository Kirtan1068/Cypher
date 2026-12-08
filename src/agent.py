"""
Cypher Agent - Local Audio Version
Removed LiveKit completely, using SimpleVAD and mem0
"""
import asyncio
import logging
import os
import traceback
import datetime
import numpy as np
from dotenv import load_dotenv

# Conversation Engine (Master Loop)
from core.conversation_engine import ConversationEngine, ConversationEvent, ConversationState

# Vision
from senses.multipipe_vision import MultiPipeVision
# from senses.vision import VisionSystem # Legacy

# STT — Faster Whisper (loaded inside ConversationEngine, referenced via self.conversation.stt)
# TTS
from plugins.free_plugins import FreeTTS

# Brain & Memory
from brain.llm import Brain

# Tools & Actions
from tools.actions import ActionHandler

load_dotenv()
logger = logging.getLogger("cypher-agent")
logging.basicConfig(level=logging.INFO)

def get_greeting():
    now = datetime.datetime.now()
    hour = now.hour
    if 5 <= hour < 12:
        return "Good morning. Cypher is online."
    elif 12 <= hour < 18:
        return "Good afternoon. Cypher is ready."
    elif 18 <= hour < 22:
        return "Good evening. Cypher at your service."
    else:
        return "Systems active. It's late, but Cypher is awake."

class CypherAgent:
    def __init__(self):
        """Initialize Cypher as event-driven agent"""
        
        # Conversation Engine (Master - controls interaction)
        logger.info("Initializing Conversation Engine...")
        self.conversation = ConversationEngine()
        logger.info("Conversation Engine initialized.")
        
        # STT — Whisper is loaded inside ConversationEngine.
        # We keep a reference here for clarity but don't create a second instance.
        self.stt = None  # Will be set to self.conversation.stt after engine starts
        
        # TTS (Text-to-Speech) - Multilingual Edge
        logger.info("Initializing TTS (Edge Multilingual)...")
        self.tts = FreeTTS()
        logger.info("TTS initialized with multilingual support.")

        # Chatterbox TTS (Optional Premium Engine)
        self.chatterbox = None
        try:
            from senses.chatterbox_tts import ChatterboxTTS
            # Check availability
            self.chatterbox = ChatterboxTTS()
            if not self.chatterbox.model:
                logger.info("Chatterbox model not loaded (missing dependency or failed init).")
                self.chatterbox = None
            else:
                logger.info("Chatterbox TTS enabled as premium voice.")
        except Exception as e:
            logger.warning(f"Could not load Chatterbox module: {e}")
            self.chatterbox = None
        
        # Language state
        self.current_language = "en-US"
        
        # Core Brain
        logger.info("Initializing Brain...")
        self.brain = Brain()
        logger.info("Brain initialized.")
        
        # Action Handler (System Integration)
        logger.info("Initializing Actions...")
        self.actions = ActionHandler()
        logger.info("Actions initialized.")
        
        # Vision System (Camera)
        logger.info("Initializing Vision System (MediaPipe)...")
        # self.vision = VisionSystem(callback=self.handle_vision_callback)
        self.vision = MultiPipeVision(callback=self.handle_vision_callback)
        self.actions.vision = self.vision # Inject into actions
        logger.info("Vision System initialized.")
        
        # Register event handlers
        logger.info("Registering event handlers...")
        self.conversation.on(ConversationEvent.USER_FINISHED_SPEAKING, self.handle_speech)
        self.conversation.on(ConversationEvent.USER_INTERRUPTED, self.handle_interruption)
        self.conversation.on(ConversationEvent.WAKEWORD_DETECTED, self.handle_wakeword)
        logger.info("Event handlers registered.")
        
        # Batching & Trigger state
        self.last_interaction_time = 0
        self.input_buffer_text = ""
        self.batch_delay = 0.3  # BUG FIX: was 0.8s — reduced for faster response
        self.trigger_keywords = [
            "hey cypher", "hi cypher", "hello cypher", # Multi-word triggers
            "play cypher", "play cipher", # Common misrecognition of "Hey Cypher"
            "cypher", "cipher", "safari", "driver",  # Original variants
            "cyber", "refer", "shekhar", "saipher", "sypher",  # Common misrecognitions
            "seifer", "safer", "cipher", "cifer",  # More phonetic variants
        ]
        self.is_active_session = False
        self.last_active_time = 0
        self.session_timeout = 30.0 # seconds
        
    async def handle_speech(self, audio_data):
        """
        Handle USER_FINISHED_SPEAKING event.
        ConversationEngine passes raw PCM bytes; we transcribe with Google STT.
        """
        try:
            print("IPC:USER_SPEAKING", flush=True)

            # BUG 1 FIX: Use Whisper (loaded in ConversationEngine) — NOT Google STT.
            # Google STT was causing "no speech recognized" on short commands, had network
            # latency, and Whisper was already loaded but completely unused.
            stt_engine = self.conversation.stt  # FasterWhisperSTT instance
            if stt_engine and stt_engine.is_available():
                logger.info("Transcribing with Faster-Whisper...")
                transcript, detected_lang = await stt_engine.transcribe(audio_data, sample_rate=16000)
            else:
                # Fallback: Google STT if Whisper somehow failed to load
                logger.warning("Whisper unavailable, falling back to Google STT")
                from plugins.free_plugins import GoogleSTT
                fallback_stt = GoogleSTT(languages=["en-US", "hi-IN"])
                transcript, detected_lang = await fallback_stt.recognize(audio_data, sample_rate=16000)

            if not transcript:
                return

            logger.info(f"STT: '{transcript}' [{detected_lang}]")
            self.current_language = detected_lang

            # Session timer: stay active for session_timeout seconds after last speech
            now = asyncio.get_event_loop().time()
            is_active_session = (now - self.last_active_time < self.session_timeout)
            has_wake_word = any(kw in transcript.lower() for kw in self.trigger_keywords)

            # Attention mode (wakeword said or ongoing session)
            if self.conversation.state == ConversationState.ATTENTION or is_active_session or has_wake_word:
                self.last_active_time = now
                self.input_buffer_text += " " + transcript

                # Batch: wait for silence before dispatching
                self.last_interaction_time = now
                await asyncio.sleep(self.batch_delay)

                if asyncio.get_event_loop().time() - self.last_interaction_time >= self.batch_delay:
                    final = self.input_buffer_text.strip()
                    self.input_buffer_text = ""
                    if final:
                        await self.execute_complex_flow(final, detected_lang)
            else:
                logger.info(f"Ignored (no wakeword, session idle): '{transcript}'")

        except Exception as e:
            logger.error(f"handle_speech error: {e}")
            import traceback
            traceback.print_exc()

            
    async def handle_interruption(self):
        """Handle USER_INTERRUPTED event"""
        logger.info("User interrupted - stopping speech")
        # ConversationEngine already stopped audio
        
    async def handle_wakeword(self):
        """Handle WAKEWORD_DETECTED event"""
        logger.info("Entering attention mode")
        # State already changed by ConversationEngine

        
    async def start(self):
        """Start the agent"""
        logger.info("Starting Cypher Agent...")
        
        # Start Vision (will run in background thread)
        self.vision.start()
        
        # Play greeting
        greeting = get_greeting()
        await self.say(greeting)
        
        logger.info("Cypher is listening...")
        print("IPC:AGENT_LISTENING", flush=True)
        
        # Start conversation engine (master loop)
        await self.conversation.run()
        
    async def run_loop(self):
        """Main audio processing loop"""
        while True:
            try:
                # Get audio frame from microphone (30ms chunks for VAD)
                frame = await self.audio_io.get_audio_frame(timeout=0.05)
                if not frame:
                    await asyncio.sleep(0.01)
                    continue
                
                # Skip if agent is speaking
                if self.is_speaking:
                    continue
                
                # Run VAD
                is_speech = self.vad.is_speech(frame, 16000)
                
                if is_speech:
                    self.speech_frames += 1
                    self.silence_frames = 0
                    
                    # Start speech detection
                    if not self.speech_active and self.speech_frames >= self.SPEECH_THRESHOLD:
                        logger.info("VAD: Speech started")
                        self.speech_active = True
                        self.audio_buffer = []
                        print("IPC:USER_SPEAKING", flush=True)
                    
                    # Collect audio
                    if self.speech_active:
                        self.audio_buffer.append(frame)
                else:
                    self.silence_frames += 1
                    self.speech_frames = 0
                    
                    # Continue collecting during short pauses
                    if self.speech_active:
                        self.audio_buffer.append(frame)
                    
                    # End speech detection
                    if self.speech_active and self.silence_frames >= self.SILENCE_THRESHOLD:
                        logger.info("VAD: Speech ended")
                        self.speech_active = False
                        self.silence_frames = 0
                        
                        # Process the speech
                        asyncio.create_task(self.process_speech_batched())
                    
            except Exception as e:
                logger.error(f"Error in run loop: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(0.1)
                
    async def process_speech_batched(self):
        """
        Hybrid Pipeline:
        1. VAD -> STT (Google Free)
        2. Wake Word Check (Search for 'cypher')
        3. Policy Gate (Intent classification)
        4. Brain/Action
        """
        try:
            if not self.audio_buffer:
                return
                
            # Concatenate and transcribe
            audio_data = b''.join(self.audio_buffer)
            self.audio_buffer = [] 
            
            # STT (Google Free - Multilingual)
            transcript, detected_lang = await self.stt.recognize(audio_data, sample_rate=16000)
            if not transcript:
                return

            logger.info(f"Buffered Input: '{transcript}'")
            
            # --- STAGE 1: WAKE WORD CHECK (Context Aware) ---
            # If session is active (sticky), we don't need wake word.
            now = asyncio.get_event_loop().time()
            is_active_session = (now - self.last_active_time < self.session_timeout)
            
            has_wake_word = any(kw in transcript.lower() for kw in self.trigger_keywords)
            
            if not is_active_session and not has_wake_word:
                logger.info(f"Ignored (No wake word & Session expired): '{transcript}'")
                return

            # Reset session timer
            self.last_active_time = now
            self.current_language = detected_lang
            self.input_buffer_text += " " + transcript
            
            # Wait for silence to group phrases (0.8s)
            self.last_interaction_time = now
            await asyncio.sleep(self.batch_delay)
            
            # Dispatch if no new speech
            if asyncio.get_event_loop().time() - self.last_interaction_time >= self.batch_delay:
                final_text = self.input_buffer_text.strip()
                self.input_buffer_text = ""
                await self.execute_complex_flow(final_text, detected_lang)
                
        except Exception as e:
            logger.error(f"Error in batch processing: {e}")
            import traceback
            traceback.print_exc()

    async def execute_complex_flow(self, text: str, lang: str):
        """
        Stage 3 & 4: Intent -> Policy -> Brain -> Action
        OPTIMIZED: Fast-path for high-confidence intents
        """
        try:
            logger.info(f"Processing Flow: '{text}'")
            print(f"IPC:USER_INPUT:{text}", flush=True)

            # 1. Intent Classification (Local Reflex)
            intent = None
            if hasattr(self.brain, 'classifier'):
                intent = self.brain.classifier.classify(text)
            
            # 2. Fast-Path Policy Gating
            # If intent is high confidence and SAFE, bypass Brain (Save API calls)
            bypass_brain = False
            response = ""
            action = None
            params = {}
            emotion = "neutral"

            if intent and intent.confidence >= 0.9:
                logger.info(f"Fast-Path: High confidence intent {intent.action} ({intent.confidence:.2f})")
                
                # Safe categories that can bypass LLM
                safe_categories = [
                    "media_control", "app_control", "time_query", 
                    "system_control", "conversation", "system_info"
                ]
                
                if intent.category in safe_categories:
                    bypass_brain = True
                    
                    # Use action mapper for direct intent->action conversion
                    if hasattr(self.brain, 'action_mapper'):
                        action, params = self.brain.action_mapper.map(intent.action, intent.params)
                    else:
                        action = intent.action
                        params = intent.params
                    
                    # Use response templates for instant natural responses
                    if hasattr(self.brain, 'response_templates'):
                        templates = self.brain.response_templates
                        
                        # Handle special cases
                        if intent.action == "get_time":
                            response = templates.get_time_response()
                        elif intent.action == "get_date":
                            response = templates.get_date_response()
                        elif intent.action == "greeting":
                            response = templates.get("greeting")
                        elif intent.action == "acknowledgment":
                            response = templates.get("acknowledgment")
                        elif intent.action == "status_query":
                            response = templates.get("status_query")
                        else:
                            response = templates.get_action_response(action, params)
                    else:
                        response = "Done."
                    
                    logger.info(f"LLM BYPASSED - Fast response: '{response}'")
            
            # 3. Brain Processing (if needed)
            if not bypass_brain:
                logger.info("Calling LLM for complex processing...")
                brain_result = await self.brain.think(text)
                response = brain_result.get("reply", "I'm listening.")
                emotion = brain_result.get("emotion", "neutral")

                action = brain_result.get("action")
                params = brain_result.get("params", {})
            
            # 4. Action Execution
            # BUG 2 FIX: was `self.action_handler` which doesn't exist — should be `self.actions`
            # This meant NO actions (open app, play music, web search) ever ran!
            executed_result = None
            if action and action != "none":
                executed_result = await self.actions.execute(action, params)
                
                # If local action produced a result (e.g. current time), speak that instead
                if executed_result and str(executed_result) != "None":
                    response = str(executed_result)

            # 5. Smart Response (Filter URLs, etc)
            await self.say(response, language=lang, emotion=emotion)
            
        except Exception as e:
            logger.error(f"Error in complex flow: {e}")
            traceback.print_exc()
    
    def _filter_response_for_tts(self, response, action=None):
        """Filter response to make it suitable for TTS (remove long URLs, paths, etc.)"""
        import re
        
        if not response:
            return "Done."
        
        original_response = response
        
        # 1. Detect and abbreviate URLs
        if "http://" in response or "https://" in response or "www." in response:
            # Replace URLs with generic message
            if action == "generate_image":
                response = "Image generated successfully. Check the result."
            elif "Navigate" in response or "search" in response.lower():
                response = "Navigating to the page."
            else:
                # Keep first part, remove URL
                response = re.sub(r'https?://[^\s]+', '[link]', response)
                response = re.sub(r'www\.[^\s]+', '[link]', response)
        
        # 2. Detect and abbreviate file paths
        if any(indicator in response for indicator in ['C:\\', 'D:\\', '/', '\\Pictures\\', '\\Documents\\']):
            # Replace long file paths with generic message
            if action == "take_screenshot":
                response = "Screenshot saved."
            elif action in ["analyze_screen", "translate_screen", "summarize_screen", "explain_screen"]:
                response = "Analysis complete. Check the result."
            elif action == "generate_image":
                response = "Image generated successfully."
            else:
                # Remove file paths but keep the rest
                response = re.sub(r'[A-Z]:\\[^\s]+', '[file]', response)
                response = re.sub(r'/[^\s]+\.(png|jpg|jpeg|pdf|txt|doc|docx)', '[file]', response)
        
        # 3. General length check (keep for very long responses)
        if len(response) > 400:
            response = response[:397] + "..."
        
        # 4. If we completely removed the response, use a default
        if not response.strip() or response.strip() in ['[link]', '[file]']:
            response = "Done."
        
        return response

    async def process_text(self, text: str):
        """Process text input (Terminal/GUI) - Always treated as 'called'"""
        await self.execute_brain_flow(text, self.current_language)

    async def say(self, text: str, language: str = None, emotion: str = None):
        """Speak text through TTS with language-aware and emotion-aware voice selection"""
        try:
            print("IPC:AGENT_SPEAKING", flush=True)
            logger.info(f"Speaking: {text} (lang: {language or 'default'}, emotion: {emotion or 'neutral'})")
            
            # Generate TTS with language-specific voice
            pcm_data = None
            sample_rate = 24000
            
            # 1. Try Chatterbox (Premium)
            if self.chatterbox:
                # Resample to 16000Hz to match LocalAudioIO
                pcm_data = await self.chatterbox.synthesize(text, target_sample_rate=16000)
                if pcm_data:
                    sample_rate = 16000
                    logger.info("Generated audio with Chatterbox (16kHz).")
            
            # 2. Fallback to Edge TTS (Free) — with emotion support
            if not pcm_data:
                pcm_data = await self.tts.synthesize(text, language=language, emotion=emotion)
                sample_rate = 24000
            
            if pcm_data:
                # Centralized playback via Conversation Engine (enables interruption!)
                self.conversation.current_audio_task = asyncio.create_task(
                    self.conversation.play_audio(pcm_data, sample_rate=sample_rate)
                )
                
                # Wait for playback to finish (or be cancelled by interruption)
                try:
                    await self.conversation.current_audio_task
                except asyncio.CancelledError:
                    logger.info("Agent TTS playback was cancelled due to interruption.")
                
            print("IPC:AGENT_SILENT", flush=True)
            
        except Exception as e:
            logger.error(f"Error in TTS: {e}")
            import traceback
            traceback.print_exc()
            self.is_speaking = False
            print("IPC:AGENT_SILENT", flush=True)

    def handle_vision_callback(self, message):
        """Handle messages from Vision System (e.g. face learned)"""
        logger.info(f"Vision Callback: {message}")
        if message.startswith("saw_face:"):
            # Update memory or potentially greet?
            # For now just log
            pass
        else:
            # Speak import messages (like "Face learned")
            asyncio.create_task(self.say(message))
            
    def stop(self):
        """Stop the agent"""
        logger.info("Stopping Cypher Agent...")
        self.audio_io.stop()
        self.vision.stop()

async def main():
    """Main entry point"""
    agent = CypherAgent()
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        agent.stop()

if __name__ == "__main__":
    asyncio.run(main())
