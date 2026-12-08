import os
import logging
import torch
import torchaudio
import numpy as np
from pathlib import Path

# Try importing Chatterbox
try:
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    CHATTERBOX_AVAILABLE = True
except ImportError:
    CHATTERBOX_AVAILABLE = False
    ChatterboxTurboTTS = None

logger = logging.getLogger("chatterbox-tts")

class ChatterboxTTS:
    """
    Adapter for Chatterbox TTS (Turbo) engine.
    Provides high-quality, local, cloneable TTS.
    """
    
    def __init__(self, device=None):
        if not CHATTERBOX_AVAILABLE:
            logger.error("Chatterbox not installed. Please install 'chatterbox-tts'.")
            self.model = None
            return
            
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Loading Chatterbox Turbo on {self.device}...")
        
        try:
            # Try loading. Note: Might require HF_TOKEN if model is gated.
            # We can try passing token=False or True if env var is set.
            self.model = ChatterboxTurboTTS.from_pretrained(device=self.device)
            self.sample_rate = self.model.sr
            logger.info("Chatterbox Turbo loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load Chatterbox model: {e}")
            logger.warning("If this is an authentication error, try running 'huggingface-cli login' or set HF_TOKEN.")
            self.model = None

    async def synthesize(self, text: str, voice_ref_path: str = None, target_sample_rate: int = None) -> bytes:
        """
        Synthesize text to audio bytes (PCM 16-bit).
        
        Args:
            text: Text to speak
            voice_ref_path: Path to .wav file to clone voice from. 
                           If None, uses default voice.
            target_sample_rate: If provided, resamples audio to this rate.
        
        Returns:
            bytes: Raw PCM audio data (int16)
        """
        if not self.model:
            return None
            
        try:
            # Generate audio
            if voice_ref_path and os.path.exists(voice_ref_path):
                wav = self.model.generate(text, audio_prompt_path=voice_ref_path)
            else:
                 wav = self.model.generate(text)
            
            # Convert text tensor/numpy to PCM bytes
            if isinstance(wav, torch.Tensor):
                wav = wav.cpu().numpy()
            
            # Ensure shape is (samples,) or (1, samples)
            if wav.ndim > 1:
                wav = wav.squeeze()
            
            # Resample if needed
            current_sr = self.model.sr
            if target_sample_rate and target_sample_rate != current_sr:
                import librosa
                wav = librosa.resample(wav, orig_sr=current_sr, target_sr=target_sample_rate)
                # No need to update self.sample_rate as it reflects the model's native rate
            
            # Normalize and clip to prevent distortion
            wav = np.clip(wav, -1.0, 1.0)
            
            # Convert to int16
            audio_int16 = (wav * 32767).astype(np.int16)
            
            return audio_int16.tobytes()
            
        except Exception as e:
            logger.error(f"Synthesis failed: {e}")
            return None
            
    def get_sample_rate(self):
        return self.sample_rate if self.model else 24000 # Default fallback
