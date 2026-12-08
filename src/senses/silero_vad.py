import os
import logging
import numpy as np
from pathlib import Path
try:
    import onnxruntime
except ImportError:
    onnxruntime = None

logger = logging.getLogger("silero-vad")

class SileroVAD:
    """
    AI-based Voice Activity Detection using Silero VAD (ONNX).
    Robust against noise and optimized for speech.
    """
    
    def __init__(self, threshold: float = 0.5, sampling_rate: int = 16000):
        self.threshold = threshold
        self.sampling_rate = sampling_rate
        self.session = None
        
        if not onnxruntime:
            logger.error("onnxruntime not installed. Silero VAD disabled.")
            return

        self._init_model()
        
        # State
        self._h = np.zeros((2, 1, 64), dtype=np.float32)
        self._c = np.zeros((2, 1, 64), dtype=np.float32)
        
    def _init_model(self):
        """Initialize ONNX model, downloading if necessary"""
        try:
            # Model path
            model_dir = Path.home() / ".cypher" / "models"
            model_dir.mkdir(parents=True, exist_ok=True)
            model_path = model_dir / "silero_vad.onnx"
            
            # Download if missing
            if not model_path.exists():
                logger.info("Downloading Silero VAD model...")
                import urllib.request
                # Updated URL to use specific commit or reliable source
                url = "https://github.com/snakers4/silero-vad/raw/master/files/silero_vad.onnx"
                # If master fails, try main or release asset
                try:
                    urllib.request.urlretrieve(url, model_path)
                except Exception:
                    # Fallback URL
                    url = "https://github.com/snakers4/silero-vad/raw/v4.0/files/silero_vad.onnx" 
                    urllib.request.urlretrieve(url, model_path)
                
                logger.info(f"Model downloaded to {model_path}")
            
            # Load session
            opts = onnxruntime.SessionOptions()
            opts.inter_op_num_threads = 1
            opts.intra_op_num_threads = 1
            opts.log_severity_level = 3
            
            self.session = onnxruntime.InferenceSession(str(model_path), providers=['CPUExecutionProvider'], sess_options=opts)
            logger.info("Silero VAD loaded successfully.")
            
        except Exception as e:
            logger.error(f"Failed to initialize Silero VAD: {e}")
            self.session = None

    def is_speech(self, audio_chunk: bytes, sample_rate: int = 16000) -> bool:
        """
        Check if audio chunk contains speech.
        Args:
            audio_chunk: Raw PCM audio bytes (int16, mono)
            sample_rate: Audio sample rate (default 16000)
        """
        if not self.session:
            return False
            
        try:
            # Convert bytes to float32 array (-1.0 to 1.0)
            audio_int16 = np.frombuffer(audio_chunk, dtype=np.int16)
            audio_float32 = audio_int16.astype(np.float32) / 32768.0
            
            # Add batch dimension: (1, N)
            input_tensor = audio_float32[np.newaxis, :]
            
            # Run inference
            # Inputs: input, sampling_rate, h, c
            ort_inputs = {
                'input': input_tensor,
                'sr': np.array([self.sampling_rate], dtype=np.int64),
                'h': self._h,
                'c': self._c
            }
            
            out, h_out, c_out = self.session.run(None, ort_inputs)
            
            # Update state
            self._h = h_out
            self._c = c_out
            
            # Output is probability (0.0 to 1.0)
            probability = out[0][0]
            
            return probability > self.threshold
            
        except Exception as e:
            # logger.error(f"VAD Inference Error: {e}")
            return False

    def reset(self):
        """Reset validation state"""
        self._h = np.zeros((2, 1, 64), dtype=np.float32)
        self._c = np.zeros((2, 1, 64), dtype=np.float32)
