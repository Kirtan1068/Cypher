"""
Simple Energy-Based Voice Activity Detection (VAD)
Pure Python implementation - no C++ dependencies
"""
import numpy as np
import logging

logger = logging.getLogger("simple-vad")

class SimpleVAD:
    """
    Energy-based Voice Activity Detection
    Detects speech by analyzing audio energy levels
    """
    
    def __init__(self, 
                 sample_rate: int = 16000,
                 frame_duration_ms: int = 30,
                 energy_threshold: float = 0.01,
                 speech_frames_threshold: int = 3,
                 silence_frames_threshold: int = 15):
        """
        Initialize VAD
        
        Args:
            sample_rate: Audio sample rate in Hz
            frame_duration_ms: Frame duration in milliseconds
            energy_threshold: Energy threshold for speech detection (0.0-1.0)
            speech_frames_threshold: Consecutive frames needed to start speech
            silence_frames_threshold: Consecutive frames needed to end speech
        """
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.frame_size = int(sample_rate * frame_duration_ms / 1000)
        self.energy_threshold = energy_threshold
        self.speech_frames_threshold = speech_frames_threshold
        self.silence_frames_threshold = silence_frames_threshold
        
        # State
        self.is_speech_active = False
        self.speech_frame_count = 0
        self.silence_frame_count = 0
        
        logger.info(f"SimpleVAD initialized: threshold={energy_threshold}, frame_size={self.frame_size}")
        
    def calculate_energy(self, audio_frame: bytes) -> float:
        """
        Calculate normalized energy of audio frame
        
        Args:
            audio_frame: Raw PCM audio bytes (int16)
            
        Returns:
            Normalized energy (0.0-1.0)
        """
        # Convert bytes to numpy array
        audio_data = np.frombuffer(audio_frame, dtype=np.int16).astype(np.float32)
        
        # Normalize to -1.0 to 1.0
        audio_data = audio_data / 32768.0
        
        # Calculate RMS energy
        energy = np.sqrt(np.mean(audio_data ** 2))
        
        return float(energy)
        
    def is_speech(self, audio_frame: bytes) -> bool:
        """
        Determine if audio frame contains speech
        
        Args:
            audio_frame: Raw PCM audio bytes (int16)
            
        Returns:
            True if speech detected, False otherwise
        """
        energy = self.calculate_energy(audio_frame)
        
        # Check if energy exceeds threshold
        if energy > self.energy_threshold:
            self.speech_frame_count += 1
            self.silence_frame_count = 0
            
            # Start speech if threshold met
            if not self.is_speech_active and self.speech_frame_count >= self.speech_frames_threshold:
                self.is_speech_active = True
                logger.debug(f"Speech started (energy: {energy:.4f})")
                return True
                
            return self.is_speech_active
        else:
            self.silence_frame_count += 1
            self.speech_frame_count = 0
            
            # End speech if silence threshold met
            if self.is_speech_active and self.silence_frame_count >= self.silence_frames_threshold:
                self.is_speech_active = False
                logger.debug(f"Speech ended (energy: {energy:.4f})")
                return False
                
            return self.is_speech_active
            
    def reset(self):
        """Reset VAD state"""
        self.is_speech_active = False
        self.speech_frame_count = 0
        self.silence_frame_count = 0


class Vad:
    """
    Compatibility wrapper to match webrtcvad API
    """
    
    def __init__(self, aggressiveness: int = 2):
        """
        Initialize VAD with aggressiveness level
        
        Args:
            aggressiveness: 0-3, higher = more aggressive filtering
                           Maps to energy threshold:
                           0 = 0.005 (very sensitive)
                           1 = 0.01  (sensitive)
                           2 = 0.02  (balanced)
                           3 = 0.04  (aggressive)
        """
        threshold_map = {
            0: 0.005,
            1: 0.01,
            2: 0.02,
            3: 0.04
        }
        
        energy_threshold = threshold_map.get(aggressiveness, 0.02)
        self.vad = SimpleVAD(energy_threshold=energy_threshold)
        
    def is_speech(self, audio_frame: bytes, sample_rate: int) -> bool:
        """
        Check if audio frame contains speech
        
        Args:
            audio_frame: Raw PCM audio bytes (int16)
            sample_rate: Sample rate in Hz
            
        Returns:
            True if speech detected, False otherwise
        """
        return self.vad.is_speech(audio_frame)

    def reset(self):
        """Reset VAD state"""
        self.vad.reset()
