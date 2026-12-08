"""
Comprehensive Cypher Component Test
Tests all features from minor to major
"""
import sys
import os
import asyncio
import logging

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cypher-test")

async def test_all_components():
    print("=" * 60)
    print("CYPHER COMPREHENSIVE COMPONENT TEST")
    print("=" * 60)
    
    results = {"passed": 0, "failed": 0, "warnings": 0}
    
    # ========== PHASE 1: Core Imports ==========
    print("\n[PHASE 1] Testing Core Imports...")
    
    try:
        from core.conversation_engine import ConversationEngine, ConversationEvent, ConversationState
        print("✅ ConversationEngine imported")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ ConversationEngine import failed: {e}")
        results["failed"] += 1
        
    try:
        from agent import CypherAgent
        print("✅ CypherAgent imported")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ CypherAgent import failed: {e}")
        results["failed"] += 1
        return results  # Can't continue without agent
        
    # ========== PHASE 2: Action Modules ==========
    print("\n[PHASE 2] Testing Action Modules...")
    
    try:
        from tools.system_actions import SystemActions
        print("✅ SystemActions imported")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ SystemActions import failed: {e}")
        results["failed"] += 1
        
    try:
        from tools.file_actions import FileActions
        print("✅ FileActions imported")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ FileActions import failed: {e}")
        results["failed"] += 1
        
    try:
        from tools.web_actions import WebActions
        print("✅ WebActions imported")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ WebActions import failed: {e}")
        results["failed"] += 1
        
    try:
        from tools.media_actions import MediaActions
        print("✅ MediaActions imported")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ MediaActions import failed: {e}")
        results["failed"] += 1
        
    try:
        from tools.actions import ActionHandler
        actions = ActionHandler()
        if actions.system and actions.files and actions.web_actions and actions.media:
            print("✅ ActionHandler initialized with all modules")
            results["passed"] += 1
        else:
            print("⚠️ ActionHandler missing some modules")
            results["warnings"] += 1
    except Exception as e:
        print(f"❌ ActionHandler failed: {e}")
        results["failed"] += 1
        
    # ========== PHASE 3: AI Senses ==========
    print("\n[PHASE 3] Testing AI Senses...")
    
    # VAD
    try:
        from senses.silero_vad import SileroVAD
        vad = SileroVAD()
        if vad.session:
            print("✅ Silero VAD initialized")
            results["passed"] += 1
        else:
            print("⚠️ Silero VAD model not loaded")
            results["warnings"] += 1
    except Exception as e:
        print(f"⚠️ Silero VAD failed (fallback available): {e}")
        results["warnings"] += 1
        
    # STT
    try:
        from plugins.free_plugins import FreeSTT
        stt = FreeSTT()
        print("✅ FreeSTT initialized")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ FreeSTT failed: {e}")
        results["failed"] += 1
        
    # TTS
    try:
        from plugins.free_plugins import FreeTTS
        tts = FreeTTS()
        print("✅ FreeTTS (Edge) initialized")
        results["passed"] += 1
    except Exception as e:
        print(f"❌ FreeTTS failed: {e}")
        results["failed"] += 1
        
    # Chatterbox TTS (optional)
    try:
        from senses.chatterbox_tts import ChatterboxTTS
        chatterbox = ChatterboxTTS()
        if chatterbox.model:
            print("✅ Chatterbox TTS initialized")
            results["passed"] += 1
        else:
            print("⚠️ Chatterbox TTS not loaded (requires HF token)")
            results["warnings"] += 1
    except Exception as e:
        print(f"⚠️ Chatterbox TTS unavailable: {e}")
        results["warnings"] += 1
        
    # Vision
    try:
        from senses.multipipe_vision import MultiPipeVision
        vision = MultiPipeVision()
        if hasattr(vision, 'mp_available') and vision.mp_available:
            print("✅ MediaPipe Vision initialized")
            results["passed"] += 1
        else:
            print("⚠️ MediaPipe Vision disabled (Python 3.13 issue)")
            results["warnings"] += 1
    except Exception as e:
        print(f"⚠️ MediaPipe Vision failed: {e}")
        results["warnings"] += 1
        
    # ========== PHASE 4: Agent Initialization ==========
    print("\n[PHASE 4] Testing Agent Initialization...")
    
    try:
        agent = CypherAgent()
        print("✅ CypherAgent initialized")
        results["passed"] += 1
        
        # Check components
        if hasattr(agent, 'conversation'):
            print("✅ ConversationEngine attached")
            results["passed"] += 1
        else:
            print("❌ ConversationEngine not attached")
            results["failed"] += 1
            
        if hasattr(agent, 'stt'):
            print("✅ STT attached")
            results["passed"] += 1
        else:
            print("❌ STT not attached")
            results["failed"] += 1
            
        if hasattr(agent, 'tts'):
            print("✅ TTS attached")
            results["passed"] += 1
        else:
            print("❌ TTS not attached")
            results["failed"] += 1
            
        if hasattr(agent, 'brain'):
            print("✅ Brain attached")
            results["passed"] += 1
        else:
            print("❌ Brain not attached")
            results["failed"] += 1
            
        if hasattr(agent, 'actions'):
            print("✅ Actions attached")
            results["passed"] += 1
        else:
            print("❌ Actions not attached")
            results["failed"] += 1
            
        if hasattr(agent, 'vision'):
            print("✅ Vision attached")
            results["passed"] += 1
        else:
            print("❌ Vision not attached")
            results["failed"] += 1
            
    except Exception as e:
        print(f"❌ Agent initialization failed: {e}")
        import traceback
        traceback.print_exc()
        results["failed"] += 1
        
    # ========== PHASE 5: Event System ==========
    print("\n[PHASE 5] Testing Event System...")
    
    try:
        engine = ConversationEngine()
        
        # Test event registration
        test_called = []
        async def test_handler(data):
            test_called.append(True)
            
        engine.on(ConversationEvent.USER_FINISHED_SPEAKING, test_handler)
        await engine.emit(ConversationEvent.USER_FINISHED_SPEAKING, b"test")
        
        if test_called:
            print("✅ Event system working")
            results["passed"] += 1
        else:
            print("❌ Event handler not called")
            results["failed"] += 1
            
        # Test state transitions
        engine.transition_state(ConversationState.LISTENING)
        if engine.state == ConversationState.LISTENING:
            print("✅ State transitions working")
            results["passed"] += 1
        else:
            print("❌ State transition failed")
            results["failed"] += 1
            
    except Exception as e:
        print(f"❌ Event system failed: {e}")
        results["failed"] += 1
        
    # ========== SUMMARY ==========
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"✅ Passed:   {results['passed']}")
    print(f"⚠️  Warnings: {results['warnings']}")
    print(f"❌ Failed:   {results['failed']}")
    print("=" * 60)
    
    if results['failed'] == 0:
        print("\n🎉 ALL CRITICAL TESTS PASSED!")
        if results['warnings'] > 0:
            print(f"⚠️  {results['warnings']} optional features unavailable (Python 3.13 compatibility)")
    else:
        print(f"\n❌ {results['failed']} CRITICAL FAILURES - Review errors above")
        
    return results

if __name__ == "__main__":
    asyncio.run(test_all_components())
