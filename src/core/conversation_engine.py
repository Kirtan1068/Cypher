import asyncio
import logging
import numpy as np
from enum import Enum
from typing import Callable, Dict
from collections import defaultdict

logger = logging.getLogger("conversation-engine")

class ConversationState(Enum):
    IDLE = "idle"           # Passive monitoring
    ATTENTION = "attention" # Wakeword detected / active session
    LISTENING = "listening" # User speaking
    THINKING = "thinking"   # STT + LLM processing
    SPEAKING = "speaking"   # TTS playing

class ConversationEvent(Enum):
    USER_STARTED_SPEAKING = "user_started_speaking"
    USER_FINISHED_SPEAKING = "user_finished_speaking"
    USER_INTERRUPTED = "user_interrupted"
    USER_TIMEOUT = "user_timeout"
    WAKEWORD_DETECTED = "wakeword_detected"
    STATE_CHANGED = "state_changed"

class ConversationEngine:
    """
    Master event loop — the nervous system of Cypher.

    Responsibilities:
    - Continuously capture mic audio
    - Run VAD to detect speech
    - Queue audio for non-blocking Whisper transcription
    - Detect interruptions (speech while SPEAKING)
    - Maintain 5-state machine
    - Emit events to agent
    """

    # VAD thresholds — tuned for laptop built-in mic
    # Each frame = 32ms at 16kHz/512 samples
    SPEECH_THRESHOLD  = 2   # FIX: was 3 (96ms lost) → 2 (64ms lost), catches speech faster
    SILENCE_THRESHOLD = 20  # FIX: was 12 (384ms) → 20 (640ms), stops cutting sentences short

    # Pre-buffer: keeps last N frames BEFORE speech detected
    # This recovers the first 1-2 words that were previously thrown away
    PRE_BUFFER_FRAMES = 10  # 320ms of audio kept before speech trigger

    def __init__(self):
        self.state = ConversationState.IDLE
        self.callbacks: Dict[ConversationEvent, list] = defaultdict(list)

        # Audio
        self.audio_io   = None
        self.vad        = None
        self.stt        = None
        self.audio_buffer = []
        # PRE-BUFFER: rolling window of last N frames captured BEFORE speech starts
        # Fixes "skips first 1-2 words" — when speech is detected, we prepend these frames
        from collections import deque
        self.pre_buffer = deque(maxlen=self.PRE_BUFFER_FRAMES)

        # Playback control
        self.is_playing_audio  = False
        self.current_audio_task = None

        # Attention timer
        import time
        self._time = time
        self.last_speech_time  = 0.0
        self.attention_timeout = 30.0  # seconds of silence → back to IDLE

        logger.info("ConversationEngine initialized")

    # ------------------------------------------------------------------
    # Event system
    # ------------------------------------------------------------------

    def on(self, event: ConversationEvent, callback: Callable):
        self.callbacks[event].append(callback)

    async def emit(self, event: ConversationEvent, *args, **kwargs):
        for cb in self.callbacks[event]:
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(*args, **kwargs)
                else:
                    cb(*args, **kwargs)
            except Exception as e:
                logger.error(f"Handler error [{event.value}]: {e}")

    def transition_state(self, new_state: ConversationState):
        if self.state != new_state:
            old = self.state
            self.state = new_state
            logger.info(f"State: {old.value} → {new_state.value}")
            asyncio.create_task(self.emit(ConversationEvent.STATE_CHANGED, old, new_state))

    # ------------------------------------------------------------------
    # Master loop
    # ------------------------------------------------------------------

    async def run(self):
        """
        Starts:
        1. Audio capture + VAD loop (main task)
        2. Background STT worker
        3. Attention-timeout checker
        """
        logger.info("Starting ConversationEngine master loop...")

        # --- Lazy imports so the engine loads fast ---
        from senses.local_audio import LocalAudioIO
        from senses.silero_vad import SileroVAD
        from senses.simple_vad import Vad
        from senses.faster_whisper_stt import FasterWhisperSTT

        # Audio I/O
        self.audio_io = LocalAudioIO(input_sample_rate=16000, output_sample_rate=24000, channels=1, chunk_size=512)
        self.audio_io.start()

        # VAD — lower threshold for laptop built-in mic (quieter, more background noise)
        try:
            self.vad = SileroVAD(threshold=0.3)  # FIX: was 0.5 — too insensitive for laptop mic
            if not self.vad.session:
                raise RuntimeError("Silero session not initialized")
            logger.info("Using Silero VAD (threshold=0.3 for laptop mic)")
        except Exception as e:
            logger.warning(f"Silero VAD unavailable, using SimpleVAD: {e}")
            self.vad = Vad(2)

        # Async STT (Whisper, non-blocking)
        self.stt = FasterWhisperSTT(model_size="small")
        if not self.stt.is_available():
            logger.warning("Whisper not loaded — transcription will be skipped")

        # Background STT queue (decouples VAD loop from slow model)
        self._stt_queue: asyncio.Queue = asyncio.Queue()

        await asyncio.gather(
            self._audio_loop(),
            self._stt_worker(),
            self._attention_timer(),
        )

    # ------------------------------------------------------------------
    # Audio capture + VAD
    # ------------------------------------------------------------------

    async def _audio_loop(self):
        speech_frames  = 0
        silence_frames = 0
        is_collecting  = False

        logger.info("Audio loop running")

        while True:
            try:
                frame = await self.audio_io.get_audio_frame(timeout=0.05)
                if not frame:
                    await asyncio.sleep(0.01)
                    continue

                # Interruption check: user speaks while Cypher is talking
                if self.is_playing_audio:
                    if self.vad.is_speech(frame, 16000):
                        logger.info("🖐 Interruption detected!")
                        await self.stop_speaking()
                        await self.emit(ConversationEvent.USER_INTERRUPTED)
                    continue

                is_speech = self.vad.is_speech(frame, 16000)

                if is_speech:
                    speech_frames  += 1
                    silence_frames  = 0

                    if not is_collecting and speech_frames >= self.SPEECH_THRESHOLD:
                        is_collecting      = True
                        # PRE-BUFFER FIX: prepend frames captured BEFORE speech was declared
                        # This recovers the first 1-2 words that VAD threshold previously ate
                        self.audio_buffer  = list(self.pre_buffer) + []
                        self.pre_buffer.clear()
                        self.last_speech_time = self._time.time()
                        await self._on_speech_start()

                    if is_collecting:
                        self.audio_buffer.append(frame)
                    else:
                        # Not yet collecting — keep rolling pre-buffer of recent frames
                        self.pre_buffer.append(frame)
                else:
                    silence_frames += 1
                    speech_frames   = 0

                    if is_collecting:
                        self.audio_buffer.append(frame)  # keep tail silence
                    else:
                        # Keep pre-buffer updated during silence too
                        self.pre_buffer.append(frame)

                    if is_collecting and silence_frames >= self.SILENCE_THRESHOLD:
                        is_collecting  = False
                        silence_frames = 0
                        audio_data     = b"".join(self.audio_buffer)
                        self.audio_buffer = []
                        # Non-blocking: hand off to STT worker
                        await self._stt_queue.put(audio_data)

            except Exception as e:
                logger.error(f"Audio loop error: {e}")
                await asyncio.sleep(0.1)

    # ------------------------------------------------------------------
    # Background STT worker — runs concurrently with audio loop
    # ------------------------------------------------------------------

    async def _stt_worker(self):
        """
        Pulls audio chunks from the queue and transcribes them.
        Because Whisper runs in a thread pool, the audio loop
        (and VAD / interruption detection) never stalls.
        """
        logger.info("STT worker running")
        while True:
            audio_data = await self._stt_queue.get()
            try:
                self.transition_state(ConversationState.THINKING)
                await self.emit(ConversationEvent.USER_FINISHED_SPEAKING, audio_data)
            except Exception as e:
                logger.error(f"STT worker error: {e}")

    # ------------------------------------------------------------------
    # Attention timeout
    # ------------------------------------------------------------------

    async def _attention_timer(self):
        while True:
            await asyncio.sleep(5)
            if self.state == ConversationState.ATTENTION:
                if self._time.time() - self.last_speech_time > self.attention_timeout:
                    self.transition_state(ConversationState.IDLE)
                    await self.emit(ConversationEvent.USER_TIMEOUT)

    # ------------------------------------------------------------------
    # Speech lifecycle helpers
    # ------------------------------------------------------------------

    async def _on_speech_start(self):
        logger.info("Speech started")
        if self.state == ConversationState.SPEAKING:
            # Unlikely path — interruption handled in audio loop
            await self.stop_speaking()
            await self.emit(ConversationEvent.USER_INTERRUPTED)
        self.transition_state(ConversationState.LISTENING)
        await self.emit(ConversationEvent.USER_STARTED_SPEAKING)

    async def handle_wakeword(self):
        """Call this when wakeword is detected."""
        logger.info("Wakeword detected → ATTENTION")
        self.transition_state(ConversationState.ATTENTION)
        self.last_speech_time = self._time.time()
        await self.emit(ConversationEvent.WAKEWORD_DETECTED)

    # ------------------------------------------------------------------
    # Audio playback (streaming TTS with interruption)
    # ------------------------------------------------------------------

    async def play_audio(self, audio_data: bytes, sample_rate: int = 24000):  # 24kHz = Edge TTS default
        """
        Play TTS audio. Stops immediately if user interrupts.
        """
        self.transition_state(ConversationState.SPEAKING)
        self.is_playing_audio = True
        try:
            if self.audio_io:
                # Appends to Output Queue instantly
                self.audio_io.play_audio(audio_data)
                
                # Calculate duration (16-bit PCM = 2 bytes per sample)
                duration = len(audio_data) / (sample_rate * 2)
                
                # Sleep for duration of audio to hold state. 
                # If interrupted, this task will be cancelled by _audio_loop.
                await asyncio.sleep(duration + 0.2)
                
        except asyncio.CancelledError:
            logger.info("Audio playback cancelled via interruption")
        except Exception as e:
            logger.error(f"Playback error: {e}")
        finally:
            self.is_playing_audio = False
            if self.state == ConversationState.SPEAKING:
                self.transition_state(ConversationState.IDLE)

    async def stop_speaking(self):
        """Immediately cancel current TTS playback."""
        logger.info("Stopping playback")
        self.is_playing_audio = False
        if self.audio_io:
            self.audio_io.output_queue.clear()
            
        if self.current_audio_task and not self.current_audio_task.done():
            self.current_audio_task.cancel()
            
        if self.state == ConversationState.SPEAKING:
            self.transition_state(ConversationState.IDLE)
