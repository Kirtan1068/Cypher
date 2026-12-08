import sys
import os
import asyncio
import logging

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("verification")

async def verify_integrations():
    print("--- Starting Integration Verification ---")
    
    # 1. Verify VAD
    print("\n[1/4] Verifying VAD (Silero)...")
    try:
        from senses.silero_vad import SileroVAD
        vad = SileroVAD()
        if vad.session:
            print("✅ Silero VAD Initialized")
        else:
            print("⚠️ Silero VAD Failed to load model (Check internet or paths)")
            
    except ImportError as e:
        print(f"❌ Silero VAD Import Failed: {e}")
    except Exception as e:
        print(f"❌ Silero VAD Error: {e}")

    # 2. Verify TTS
    print("\n[2/4] Verifying TTS (Chatterbox)...")
    try:
        from senses.chatterbox_tts import ChatterboxTTS
        tts = ChatterboxTTS()
        if tts.model:
            print("✅ Chatterbox TTS Initialized")
        else:
            print("⚠️ Chatterbox TTS Failed to load (Check requirements or paths)")
    except ImportError as e:
        print(f"❌ Chatterbox Import Failed: {e}")
    except Exception as e:
        print(f"❌ Chatterbox Error: {e}")

    # 3. Verify Vision
    print("\n[3/4] Verifying Vision (MediaPipe)...")
    try:
        from senses.multipipe_vision import MultiPipeVision
        vision = MultiPipeVision()
        # Just check if attributes exist, don't start loop
        if vision.face_detection and vision.mp_face_detection:
            print("✅ MediaPipe Vision Initialized")
        else:
            print("❌ MediaPipe Vision Initialization incomplete")
    except ImportError as e:
        print(f"❌ MediaPipe Vision Import Failed: {e}")
    except Exception as e:
        print(f"❌ MediaPipe Vision Error: {e}")

    # 4. Verify Actions
    print("\n[4/4] Verifying ActionHandler...")
    try:
        from tools.actions import ActionHandler
        actions = ActionHandler()
        
        # Check sub-modules
        if actions.system and actions.files and actions.web_actions and actions.media:
            print("✅ ActionHandler Sub-modules Initialized")
        else:
            print("❌ ActionHandler missing sub-modules")
            
        # Check delegation
        if hasattr(actions, 'action_handler') or hasattr(actions, 'execute'):
             print("✅ ActionHandler.execute exists")
             
    except ImportError as e:
        print(f"❌ ActionHandler Import Failed: {e}")
    except Exception as e:
        print(f"❌ ActionHandler Error: {e}")

    print("\n--- Verification Complete ---")

if __name__ == "__main__":
    asyncio.run(verify_integrations())
