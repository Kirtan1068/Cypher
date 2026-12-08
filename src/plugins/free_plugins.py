"""
Free STT/TTS Plugins - Multilingual Support
Fallback to free Google STT when Cloud credentials not available
"""
import asyncio
import logging
import io
import numpy as np
import edge_tts
import av
import speech_recognition as sr

logger = logging.getLogger("free-plugins")

# Try to import Google Cloud Speech, fallback to SpeechRecognition
try:
    from google.cloud import speech_v1p1beta1 as speech
    GOOGLE_CLOUD_AVAILABLE = True
    logger.info("Google Cloud Speech API available")
except Exception as e:
    GOOGLE_CLOUD_AVAILABLE = False
    logger.warning(f"Google Cloud Speech not available, using free API: {e}")

# Multilingual voice mapping for Edge TTS
EDGE_VOICES = {
    "en": "en-US-AndrewMultilingualNeural",
    "hi": "hi-IN-SwaraNeural",
    "es": "es-ES-AlvaroNeural",
    "fr": "fr-FR-HenriNeural",
    "de": "de-DE-ConradNeural",
    "ja": "ja-JP-KeitaNeural",
    "zh": "zh-CN-YunxiNeural",
    "ar": "ar-SA-HamedNeural",
    "pt": "pt-BR-AntonioNeural",
    "ru": "ru-RU-DmitryNeural",
}

# Emotion-aware voice styles
EMOTION_VOICES = {
    "neutral":   "en-US-AndrewMultilingualNeural",
    "happy":     "en-US-AndrewMultilingualNeural",
    "focused":   "en-US-GuyNeural",
    "sad":       "en-US-AndrewMultilingualNeural",
    "confused":  "en-US-AndrewMultilingualNeural",
    "tired":     "en-US-AndrewMultilingualNeural",
    "hinglish":  "hi-IN-SwaraNeural",
}

class GoogleSTT:
    """Google Speech-to-Text with multilingual support (with free fallback)"""
    
    def __init__(self, languages=None):
        """
        Initialize Google STT
        
        Args:
            languages: List of language codes (e.g., ["en-US", "hi-IN", "es-ES"])
                      If None, defaults to ["en-US"]
        """
        self.languages = languages or ["en-US"]
        self.use_cloud = GOOGLE_CLOUD_AVAILABLE
        
        if self.use_cloud:
            try:
                self.client = speech.SpeechClient()
                logger.info(f"Google Cloud STT initialized with languages: {self.languages}")
            except Exception as e:
                logger.warning(f"Google Cloud STT failed to initialize: {e}")
                self.use_cloud = False
                
        if not self.use_cloud:
            self.recognizer = sr.Recognizer()
            logger.info(f"Using free Google STT with primary language: {self.languages[0]}")
        
    async def recognize(self, audio_data: bytes, sample_rate: int = 16000) -> tuple[str, str]:
        """
        Recognize speech from audio data
        
        Args:
            audio_data: Raw PCM audio bytes (int16)
            sample_rate: Sample rate in Hz
            
        Returns:
            Tuple of (transcript, detected_language)
        """
        if self.use_cloud:
            return await self._recognize_cloud(audio_data, sample_rate)
        else:
            return await self._recognize_free(audio_data, sample_rate)
            
    async def _recognize_cloud(self, audio_data: bytes, sample_rate: int) -> tuple[str, str]:
        """Use Google Cloud Speech API"""
        try:
            # Configure recognition
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=sample_rate,
                language_code=self.languages[0],
                alternative_language_codes=self.languages[1:] if len(self.languages) > 1 else [],
                enable_automatic_punctuation=True,
                model="latest_long",
            )
            
            audio = speech.RecognitionAudio(content=audio_data)
            
            # Perform recognition
            response = await asyncio.to_thread(
                self.client.recognize,
                config=config,
                audio=audio
            )
            
            if not response.results:
                logger.info("Google Cloud STT: No speech recognized")
                return "", self.languages[0]
            
            result = response.results[0]
            transcript = result.alternatives[0].transcript
            detected_lang = result.language_code if hasattr(result, 'language_code') else self.languages[0]
            
            logger.info(f"Google Cloud STT: '{transcript}' (lang: {detected_lang})")
            return transcript, detected_lang
            
        except Exception as e:
            logger.error(f"Google Cloud STT Error: {e}")
            return "", self.languages[0]
            
    async def _recognize_free(self, audio_data: bytes, sample_rate: int) -> tuple[str, str]:
        """Use free Google STT via SpeechRecognition"""
        try:
            # Convert to AudioData format
            audio = sr.AudioData(audio_data, sample_rate, 2)  # 16-bit = 2 bytes
            
            # Try to recognize with primary language
            primary_lang = self.languages[0]
            
            text = await asyncio.to_thread(
                self.recognizer.recognize_google,
                audio,
                language=primary_lang
            )
            
            logger.info(f"Free Google STT: '{text}' (lang: {primary_lang})")
            return text, primary_lang
            
        except sr.UnknownValueError:
            logger.info("Free Google STT: No speech recognized")
            return "", self.languages[0]
        except Exception as e:
            logger.error(f"Free Google STT Error: {e}")
            return "", self.languages[0]


class EdgeTTS:
    """Edge TTS with multilingual support"""
    
    def __init__(self, default_voice="en-US-AndrewMultilingualNeural"):
        """
        Initialize Edge TTS
        
        Args:
            default_voice: Default voice to use
        """
        self.default_voice = default_voice
        self.voice_map = EDGE_VOICES
        logger.info(f"Edge TTS initialized with default voice: {default_voice}")
        
    def get_voice_for_language(self, lang_code: str) -> str:
        """
        Get appropriate voice for language code
        
        Args:
            lang_code: Language code (e.g., "en-US", "hi-IN")
            
        Returns:
            Voice name for Edge TTS
        """
        # Extract base language (e.g., "en" from "en-US")
        base_lang = lang_code.split("-")[0]
        return self.voice_map.get(base_lang, self.default_voice)
        
    async def synthesize(self, text: str, language: str = None, emotion: str = None) -> bytes:
        """
        Synthesize speech from text
        
        Args:
            text: Text to speak
            language: Language code (optional, auto-detects from text)
            emotion: Emotion from Brain (optional, selects voice style)
            
        Returns:
            PCM audio data (int16, 16kHz mono)
        """
        try:
            # Select voice: emotion > language > default
            if emotion and emotion in EMOTION_VOICES:
                voice = EMOTION_VOICES[emotion]
                logger.info(f"Edge TTS: Using emotion voice ({emotion}): {voice}")
            elif language:
                voice = self.get_voice_for_language(language)
            else:
                voice = self.default_voice
                
            logger.info(f"Edge TTS: Synthesizing with voice {voice}")
            
            # Retry logic for network stability
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    # Generate audio
                    communicate = edge_tts.Communicate(text, voice)
                    mp3_data = b''
                    
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            mp3_data += chunk["data"]
                            
                    if mp3_data:
                        break # Success
                except Exception as e:
                    logger.warning(f"Edge TTS Attempt {attempt+1}/{max_retries} failed: {e}")
                    if attempt == max_retries - 1:
                        raise e
                    await asyncio.sleep(1 * (attempt + 1))
            
            if not mp3_data:
                logger.warning("Edge TTS: No audio generated after retries")
                return b''
                
            # Convert MP3 to PCM (16kHz mono int16)
            pcm_data = await asyncio.to_thread(self._mp3_to_pcm, mp3_data)
            logger.info(f"Edge TTS: Generated {len(pcm_data)} bytes of audio")
            
            return pcm_data
            
        except Exception as e:
            logger.error(f"Edge TTS Error: {e}")
            # Non-blocking error - return silent audio or nothing so agent doesn't crash
            return b''
            
    def _mp3_to_pcm(self, mp3_data: bytes) -> bytes:
        """Convert MP3 to PCM using PyAV"""
        try:
            mp3_buffer = io.BytesIO(mp3_data)
            container = av.open(mp3_buffer)
            stream = container.streams.audio[0]
            
            # Resample to 16kHz mono
            resampler = av.AudioResampler(
                format='s16',
                layout='mono',
                rate=16000
            )
            
            pcm_chunks = []
            for frame in container.decode(stream):
                for resampled in resampler.resample(frame):
                    pcm_chunks.append(resampled.to_ndarray().tobytes())
                    
            return b''.join(pcm_chunks)
            
        except Exception as e:
            logger.error(f"MP3 to PCM conversion error: {e}")
            return b''


# Backward compatibility aliases
FreeSTT = GoogleSTT
FreeTTS = EdgeTTS
