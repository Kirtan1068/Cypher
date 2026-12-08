"""
Cypher Launcher
Start the Cypher Intelligence Console (GUI).
"""
import sys
import os
import subprocess

def main():
    # Ensure dependencies are installed
    # (Optional: check for PySide6)
    
    # Path to gui script
    script_path = os.path.join(os.path.dirname(__file__), "src", "gui.py")
    
    if not os.path.exists(script_path):
        print(f"Error: Could not find {script_path}")
        return
    
    print("Initializing Cypher UI...")
    
    # Run the GUI script
    # We use subprocess to run it in the same environment
    try:
        subprocess.run([sys.executable, script_path], check=True)
    except KeyboardInterrupt:
        print("\nSee you next time!")
    except Exception as e:
        print(f"Error running Cypher: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
