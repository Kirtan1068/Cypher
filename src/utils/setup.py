import os
import tkinter as tk
from tkinter import simpledialog, messagebox
from pathlib import Path

def check_setup():
    """
    Checks if the environment is set up correctly (API Key).
    If not, prompts the user via GUI.
    """
    env_path = Path(".env")
    
    # Check if .env exists and has key
    api_key = os.environ.get("GEMINI_API_KEY")
    
    # Reload from file if not in env var yet
    if env_path.exists():
        with open(env_path, "r") as f:
            for line in f:
                if line.startswith("GEMINI_API_KEY="):
                    api_key = line.strip().split("=", 1)[1]
                    if api_key:
                        os.environ["GEMINI_API_KEY"] = api_key
                        return True

    # If we are here, Key is missing. Launch Wizard.
    root = tk.Tk()
    root.withdraw() # Hide main window

    # Prompt
    key = simpledialog.askstring(
        "Cypher Setup", 
        "Welcome to Cypher!\n\nPlease enter your Google Gemini API Key to activate my Brain:",
        parent=root
    )
    
    if key and key.strip():
        # Save to .env
        with open(env_path, "w") as f:
            f.write(f"GEMINI_API_KEY={key.strip()}\n")
        
        os.environ["GEMINI_API_KEY"] = key.strip()
        messagebox.showinfo("Setup Complete", "Brain activated! Cypher is starting...")
        root.destroy()
        return True
    else:
        messagebox.showerror("Setup Failed", "API Key is required for Cypher to function.")
        root.destroy()
        return False

if __name__ == "__main__":
    check_setup()
