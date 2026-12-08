"""
Local Audio I/O using sounddevice
Replaces LiveKit client for direct microphone and speaker access
"""
import asyncio
import logging
import numpy as np
import sounddevice as sd
from queue import Queue
from collections import deque
from typing import Optional, Callable

logger = logging.getLogger("local-audio")

class LocalAudioIO:
        def __init__(
        self,
        sample_rate: int = 16000,       # mic input rate (Whisper expects 16kHz)
        output_sample_rate: int = 24000, # speaker output rate (Edge TTS outputs 24kHz)
        channels: int = 1,
        chunk_size: int = 512,
    ):
        self.sample_rate = sample_rate
        self.output_sample_rate = output_sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        
        self.input_queue = Queue()
        self.output_queue = deque()
        
        self.input_stream: Optional[sd.InputStream] = None
        self.output_stream: Optional[sd.OutputStream] = None
        
        self.on_audio_frame: Optional[Callable] = None
        self.running = False
        
    def _input_callback(self, indata, frames, time, status):
        """Callback for microphone input"""
        if status:
            logger.warning(f"Input status: {status}")
        
        # Convert to float32 mono
        audio_float = indata[:, 0].copy()
        
        # NOISE GATE: suppress frames that are just background noise
        # Laptop mics pick up fan noise, keyboard clicks etc.
        rms = np.sqrt(np.mean(audio_float ** 2))
        noise_gate_threshold = 0.005  # silence below this RMS level
        if rms < noise_gate_threshold:
            audio_float = np.zeros_like(audio_float)
        else:
            # NORMALIZATION: boost quiet laptop mic input
            # Laptop mics are often 3-5x quieter than external mics
            # Normalize to 70% of max to give Silero VAD consistent signal
            max_val = np.max(np.abs(audio_float))
            if max_val > 0.01:  # avoid divide-by-near-zero
                audio_float = audio_float / max_val * 0.7
        
        # Convert to int16 and queue
        audio_data = (audio_float * 32767).astype(np.int16)
        self.input_queue.put(audio_data.tobytes())
        
    def _output_callback(self, outdata, frames, time, status):
        """Callback for speaker output"""
        if status:
            logger.warning(f"Output status: {status}")
        
        if self.output_queue:
            data = self.output_queue.popleft()
            # Convert bytes to float32
            audio_array = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32767.0
            
            # Handle size mismatch: truncate or pad as needed
            if len(audio_array) > frames:
                # Truncate and put remainder back in queue
                outdata[:, 0] = audio_array[:frames]
                remainder = (audio_array[frames:] * 32767.0).astype(np.int16).tobytes()
                self.output_queue.appendleft(remainder)
            elif len(audio_array) < frames:
                # Pad with zeros
                outdata[:len(audio_array), 0] = audio_array
                outdata[len(audio_array):, 0] = 0
            else:
                # Perfect fit
                outdata[:, 0] = audio_array
        else:
            outdata.fill(0)
    
    def start(self):
        """Start audio streams"""
        logger.info("Starting local audio I/O...")
        
        # Start input stream (microphone)
        self.input_stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            callback=self._input_callback,
            blocksize=self.chunk_size,
            dtype=np.float32,
        )
        
        # Start output stream (speaker) — 24kHz to match Edge TTS output
        self.output_stream = sd.OutputStream(
            samplerate=self.output_sample_rate,
            channels=self.channels,
            callback=self._output_callback,
            blocksize=self.chunk_size,
            dtype=np.float32,
        )
        
        self.input_stream.start()
        self.output_stream.start()
        self.running = True
        
        logger.info(f"Audio I/O started: mic={self.sample_rate}Hz, speaker={self.output_sample_rate}Hz, {self.channels}ch")
        
    def stop(self):
        """Stop audio streams"""
        logger.info("Stopping local audio I/O...")
        self.running = False
        
        if self.input_stream:
            self.input_stream.stop()
            self.input_stream.close()
            
        if self.output_stream:
            self.output_stream.stop()
            self.output_stream.close()
            
        logger.info("Audio I/O stopped")
        
    async def get_audio_frame(self, timeout: float = 0.1) -> Optional[bytes]:
        """
        Get audio frame from microphone
        
        Args:
            timeout: Timeout in seconds
            
        Returns:
            Audio data as bytes, or None if timeout
        """
        try:
            # Use to_thread to prevent blocking the asyncio loop
            return await asyncio.to_thread(self.input_queue.get, timeout=timeout)
        except:
            return None
            
    def play_audio(self, audio_data: bytes):
        """
        Play audio through speaker
        
        Args:
            audio_data: Audio data as bytes (int16)
        """
        self.output_queue.append(audio_data)
        
    async def audio_loop(self):
        """Async loop to process audio frames"""
        while self.running:
            frame = await self.get_audio_frame(timeout=0.05)
            if frame and self.on_audio_frame:
                await self.on_audio_frame(frame)
            await asyncio.sleep(0.01)
