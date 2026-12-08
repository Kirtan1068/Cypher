try:
    import mediapipe as mp
    print(f"MediaPipe Version: {mp.__version__}")
    
    try:
        from mediapipe.python.solutions import face_detection
        print("Imported face_detection from mediapipe.python.solutions")
    except ImportError as e:
        print(f"Failed explicit import: {e}")

    if hasattr(mp, 'solutions'):
        print("mp.solutions exists")
    else:
        print("mp.solutions DOES NOT exist")
        
except ImportError as e:
    print(f"Import failed: {e}")
