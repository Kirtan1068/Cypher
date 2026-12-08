import os
import sys
import logging
import asyncio
import psutil
import requests
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger()

def check_step(name, func):
    try:
        print(f"[*] Checking {name}...", end=" ", flush=True)
        result = func()
        if asyncio.iscoroutine(result):
            result = asyncio.run(result)
        print("✅ PASS")
        return True
    except Exception as e:
        print(f"❌ FAIL ({e})")
        return False

def check_imports():
    import google.generativeai
    import pyttsx3
    import speech_recognition
    import playwright
    import pytesseract
    import PIL
    import pyautogui
    import screen_brightness_control
    return "All imports successful"

def check_api_key():
    # Try loading from .env manually (current dir or parent)
    env_paths = [
        os.path.join(os.path.dirname(__file__), ".env"),
        os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    ]
    
    for env_path in env_paths:
        if os.path.exists(env_path):
            with open(env_path, "r") as f:
                for line in f:
                    if line.startswith("GEMINI_API_KEY="):
                        os.environ["GEMINI_API_KEY"] = line.strip().split("=", 1)[1]
                        break
            if os.environ.get("GEMINI_API_KEY"): break
    
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise Exception("GEMINI_API_KEY not found in environment variables or .env")
    return "API Key present"

def check_internet():
    try:
        requests.get("https://www.google.com", timeout=5)
    except:
        raise Exception("No internet connection")

def check_tesseract():
    paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
    ]
    found = False
    for p in paths:
        if os.path.exists(p):
            found = True
            break
    if not found:
        raise Exception("Tesseract.exe not found in standard paths")

async def check_browser():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await browser.close()

def check_filesystem():
    test_file = "test_verify.txt"
    with open(test_file, "w") as f:
        f.write("test")
    with open(test_file, "r") as f:
        content = f.read()
    os.remove(test_file)
    if content != "test":
        raise Exception("File I/O mismatch")

def check_system_stats():
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    battery = psutil.sensors_battery()
    return f"CPU: {cpu}%, RAM: {ram}%"

def main():
    print(f"\n=== Cypher System Verification ({datetime.now()}) ===\n")
    
    checks = [
        ("Python Dependencies", check_imports),
        ("Internet Connectivity", check_internet),
        ("Gemini API Key", check_api_key),
        ("Tesseract OCR", check_tesseract),
        ("Browser Engine (Playwright)", check_browser),
        ("File System Access", check_filesystem),
        ("System Sensors (CPU/RAM)", check_system_stats)
    ]
    
    passed = 0
    for name, func in checks:
        if check_step(name, func):
            passed += 1
            
    print(f"\n=== Result: {passed}/{len(checks)} Checks Passed ===")
    if passed == len(checks):
        print("\n🎉 SYSTEM IS FULLY OPERATIONAL")
    else:
        print("\n⚠️ SOME CHECKS FAILED - Review errors above")

if __name__ == "__main__":
    main()
