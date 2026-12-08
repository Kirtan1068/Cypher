import sys
import os
import asyncio
import logging

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test")

async def test_conversation_engine():
    print("--- Testing ConversationEngine Integration ---")
    
    # 1. Test ConversationEngine import
    print("\n[1/3] Testing ConversationEngine import...")
    try:
        from core.conversation_engine import ConversationEngine, ConversationEvent, ConversationState
        print("✅ ConversationEngine imported successfully")
    except ImportError as e:
        print(f"❌ ConversationEngine import failed: {e}")
        return
        
    # 2. Test initialization
    print("\n[2/3] Testing ConversationEngine initialization...")
    try:
        engine = ConversationEngine()
        print(f"✅ ConversationEngine initialized (state: {engine.state.value})")
    except Exception as e:
        print(f"❌ Initialization failed: {e}")
        return
        
    # 3. Test event registration
    print("\n[3/3] Testing event registration...")
    try:
        test_called = []
        
        async def test_handler(audio_data):
            test_called.append(True)
            
        engine.on(ConversationEvent.USER_FINISHED_SPEAKING, test_handler)
        print("✅ Event handler registered")
        
        # Test emit
        await engine.emit(ConversationEvent.USER_FINISHED_SPEAKING, b"test")
        if test_called:
            print("✅ Event handler called successfully")
        else:
            print("❌ Event handler not called")
            
    except Exception as e:
        print(f"❌ Event registration failed: {e}")
        
    print("\n--- Test Complete ---")

if __name__ == "__main__":
    asyncio.run(test_conversation_engine())
