"""
Faster-Whisper Streaming STT
Low-latency speech-to-text using faster-whisper (CTranslate2 backend)
Supports multiple languages including Hinglish
"""
import asyncio
import logging
import numpy as np
from pathlib import Path

logger = logging.getLogger("faster-whisper-stt")

class FasterWhisperSTT:
    SUPPORTED_LANGUAGES = {
        "en": "en-US",
        "hi": "hi-IN",
        "es": "es-ES",
        "fr": "fr-FR",
        "de": "de-DE",
        "zh": "zh-CN",
        "ja": "ja-JP",
        "ar": "ar-SA",
    }
    
    def __init__(self, model_size: str = "small", device: str = "cpu"):
        self.model = None
        self.model_size = model_size
        self.device = device
        self._load_model()
        
    def _load_model(self):
        """Load the Whisper model (runs once at startup)."""
        try:
            from faster_whisper import WhisperModel

            # FORCED CPU — cublas64_12.dll (CUDA 12) is missing on this machine.
            # CUDA init succeeds but crashes on first transcription call with DLL error.
            # The try/except CUDA fallback doesn't catch this because the error happens
            # during inference, not during WhisperModel() construction.
            #
            # CPU + int8 quantization is fast enough: ~0.3-0.8s per utterance.
            # To re-enable GPU: install CUDA 12 Toolkit + cuDNN 8, change device to "cuda"
            logger.info(f"Loading Whisper '{self.model_size}' on CPU (int8)...")
            self.model = WhisperModel(
                self.model_size,
                device="cpu",
                compute_type="int8",
                download_root=str(Path.home() / ".cypher" / "whisper_models"),
                cpu_threads=4,       # Use 4 threads for faster CPU inference
                num_workers=1,
            )
            logger.info(f"Whisper '{self.model_size}' loaded on CPU (int8)")

        except ImportError:
            logger.warning("faster-whisper not installed. Run: pip install faster-whisper")
            self.model = None
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            self.model = None
            
    def is_available(self) -> bool:
        return self.model is not None
        
    async def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> tuple[str, str]:
        if not self.model:
            logger.warning("Whisper model not loaded")
            return "", "en-US"
        if not audio_data:
            return "", "en-US"
        try:
            loop = asyncio.get_event_loop()
            transcript, lang = await loop.run_in_executor(
                None, self._transcribe_sync, audio_data, sample_rate
            )
            return transcript, lang
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return "", "en-US"
            
    def _transcribe_sync(self, audio_data: bytes, sample_rate: int) -> tuple[str, str]:
        """Synchronous transcription (runs in thread executor)."""
        try:
            audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
            
            segments, info = self.model.transcribe(
                audio_np,
                beam_size=1,
                best_of=1,
                temperature=0,
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=400,
                    threshold=0.3,
                ),
                language=None,
                condition_on_previous_text=False,
                no_speech_threshold=0.6,
                log_prob_threshold=-1.0,
                compression_ratio_threshold=2.4,
            )
            
            text_parts = [s.text.strip() for s in segments]
            transcript = " ".join(text_parts).strip()
            
            # Filter common Whisper hallucinations on silence/noise
            hallucinations = {
                "thank you", "thanks for watching", "please subscribe",
                "you", ".", "", "thanks", "thank you for watching",
                "bye", "goodbye", "see you next time", "subtitles by",
                "transcribed by", "www.", ".com",
            }
            if transcript.lower() in hallucinations or len(transcript) < 2:
                logger.info("Whisper: hallucination filtered")
                return "", "en-US"
            
            detected_lang = info.language if info else "en"
            locale = self.SUPPORTED_LANGUAGES.get(detected_lang, f"{detected_lang}-{detected_lang.upper()}")
            
            logger.info(f"Whisper [{locale}]: '{transcript}'")
            return transcript, locale
            
        except Exception as e:
            logger.error(f"Sync transcription error: {e}")
            return "", "en-US"
