
import sounddevice as sd
import numpy as np
import time

def check_audio():
    print("--- AUDIO DIAGNOSTICS ---")
    
    # List devices
    print("\n[Input Devices]")
    try:
        devices = sd.query_devices()
        input_device = sd.default.device[0]
        for i, d in enumerate(devices):
            if d['max_input_channels'] > 0:
                mark = "*" if i == input_device else " "
                print(f"{mark} {i}: {d['name']} (Ch: {d['max_input_channels']})")
    except Exception as e:
        print(f"Error listing devices: {e}")
        return

    print(f"\nDefault Input Device ID: {input_device}")
    
    # Energy test
    print("\n[Microphone Test] - Speak now...")
    try:
        duration = 5  # seconds
        fs = 16000
        
        def callback(indata, frames, time, status):
            if status:
                print(f"Status: {status}")
            volume_norm = np.linalg.norm(indata) * 10
            bars = "|" * int(volume_norm)
            print(f"Level: {int(volume_norm)} {bars}", end='\r')
            
        with sd.InputStream(callback=callback, channels=1, samplerate=fs):
            time.sleep(duration)
            
        print("\nTest completed.")
        
    except Exception as e:
        print(f"Microphone test failed: {e}")

if __name__ == "__main__":
    check_audio()
