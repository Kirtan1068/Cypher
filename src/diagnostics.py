import asyncio
import logging
import sys
import os

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

# Adjust path to import src
sys.path.append(os.path.join(os.getcwd(), 'src'))

from tools.actions import ActionHandler

async def run_diagnostics():
    print("--- CYPHER SYSTEM DIAGNOSTICS ---")
    actions = ActionHandler()
    loop = asyncio.get_running_loop()
    
    results = {}

    # 1. System Info
    print("\n[Testing System Info]...")
    try:
        info = await loop.run_in_executor(None, actions.system_info)
        results["System Info"] = f"PASS ({info})"
    except Exception as e:
        results["System Info"] = f"FAIL ({e})"

    # 2. Battery
    print("[Testing Battery]...")
    try:
        bat = await loop.run_in_executor(None, actions.get_battery_status)
        results["Battery"] = f"PASS ({bat})"
    except Exception as e:
        results["Battery"] = f"FAIL ({e})"

    # 3. File Search (Self-check)
    print("[Testing File Search]...")
    try:
        # Search for this very file or requirements.txt
        res = await loop.run_in_executor(None, lambda: actions.search_file("requirements.txt"))
        if "Found" in res:
            results["File Search"] = "PASS"
        else:
            results["File Search"] = f"FAIL (Output: {res})"
    except Exception as e:
        results["File Search"] = f"FAIL ({e})"

    # 4. Translation
    print("[Testing Translation]...")
    try:
        trans = await loop.run_in_executor(None, lambda: actions.translate("Hello", "es"))
        if "Hola" in trans or "Translation failed" not in trans:
             results["Translation"] = f"PASS ({trans})"
        else:
             results["Translation"] = f"FAIL ({trans})"
    except Exception as e:
        results["Translation"] = f"FAIL ({e})"

    # 5. Password Gen
    print("[Testing Security Tools]...")
    try:
        pwd = await loop.run_in_executor(None, lambda: actions.generate_password(10))
        if len(pwd) == 10:
             results["Password Gen"] = "PASS"
        else:
             results["Password Gen"] = "FAIL"
    except Exception as e:
        results["Password Gen"] = f"FAIL ({e})"

    # 6. VM List
    try:
        vms = await loop.run_in_executor(None, actions.vm_manager.list_vms)
        results["VM Manager"] = f"PASS (Found {len(vms)} VMs)"
    except Exception as e:
        results["VM Manager"] = f"FAIL ({e})"

    # 7. Media (Volume Tweak)
    print("[Testing Media Control]...")
    try:
        # Toggle Mute twice to test without disturbing much
        await loop.run_in_executor(None, lambda: actions.media_control("mute"))
        await asyncio.sleep(0.5)
        await loop.run_in_executor(None, lambda: actions.media_control("unmute"))
        results["Media Control"] = "PASS (Mute/Unmute toggle)"
    except Exception as e:
        results["Media Control"] = f"FAIL ({e})"
        
    print("\n--- RESULTS ---")
    for k, v in results.items():
        print(f"{k:<20}: {v}")

if __name__ == "__main__":
    asyncio.run(run_diagnostics())
