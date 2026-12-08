import os
import hashlib
import logging
import subprocess
import psutil
import threading
import time
import shutil
from datetime import datetime

# Try to import watchdog, but don't fail if missing (graceful degradation)
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    logging.warning("Watchdog not installed. Honeypot feature disabled.")

class SecurityGuardian:
    def __init__(self, notification_callback=None):
        self.notification_callback = notification_callback
        self.honeypot_path = os.path.join(os.path.expanduser("~"), ".cypher", "honey_passwords.txt")
        self.core_files = [
            "src/main.py",
            "src/coordinator.py",
            "src/brain/llm.py",
            "src/tools/actions.py"
        ]
        self.integrity_hashes = {}
        self.observer = None
        
        # Initialize
        self._setup_honeypot()
        self._snapshot_integrity()

    # --- Core Defense ---
    def scan_file(self, file_path):
        """Scan a file using Windows Defender"""
        if not os.path.exists(file_path):
            return "File not found."
        
        defender_path = r"C:\Program Files\Windows Defender\MpCmdRun.exe"
        if not os.path.exists(defender_path):
            return "Windows Defender not found."

        try:
            # -Scan -ScanType 3 -File <path>
            result = subprocess.run(
                [defender_path, "-Scan", "-ScanType", "3", "-File", file_path],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                return f"✅ Clean: No threats found in {os.path.basename(file_path)}"
            elif result.returncode == 2:
                return f"⚠️ THREAT DETECTED in {os.path.basename(file_path)}! Defender has taken action."
            else:
                return f"Scan Error: {result.stderr}"
        except Exception as e:
            return f"Scan failed: {e}"

    def _snapshot_integrity(self):
        """Calculate hashes of core files"""
        for rel_path in self.core_files:
            abs_path = os.path.abspath(rel_path)
            if os.path.exists(abs_path):
                self.integrity_hashes[rel_path] = self._calculate_hash(abs_path)

    def verify_integrity(self):
        """Check if core files have been modified"""
        issues = []
        for rel_path, original_hash in self.integrity_hashes.items():
            abs_path = os.path.abspath(rel_path)
            if not os.path.exists(abs_path):
                issues.append(f"MISSING: {rel_path}")
                continue
            
            current_hash = self._calculate_hash(abs_path)
            if current_hash != original_hash:
                issues.append(f"MODIFIED: {rel_path} (Potential Tampering)")
        
        if not issues:
            return "✅ System Integrity Verified. No tampering detected."
        else:
            return "⚠️ INTEGRITY WARNING:\n" + "\n".join(issues)

    def _calculate_hash(self, path):
        sha256_hash = hashlib.sha256()
        with open(path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    # --- Honeypot Trap ---
    def _setup_honeypot(self):
        """Create a fake sensitive file to trap ransomware/spyware"""
        os.makedirs(os.path.dirname(self.honeypot_path), exist_ok=True)
        if not os.path.exists(self.honeypot_path):
            with open(self.honeypot_path, "w") as f:
                f.write("Facebook: user@example.com / pass123\nBank: 1234-5678-9012 / pin: 0000")
        
        if WATCHDOG_AVAILABLE:
            self._start_honeypot_monitor()

    def _start_honeypot_monitor(self):
        class HoneypotHandler(FileSystemEventHandler):
            def __init__(self, callback):
                self.callback = callback
            
            def on_modified(self, event):
                if event.src_path.endswith("honey_passwords.txt"):
                    self.callback("⚠️ HONEYPOT TRIGGERED! Unauthorized access to sensitive file detected!")

        event_handler = HoneypotHandler(self._trigger_alarm)
        self.observer = Observer()
        self.observer.schedule(event_handler, os.path.dirname(self.honeypot_path), recursive=False)
        self.observer.start()

    def _trigger_alarm(self, message):
        logging.warning(message)
        if self.notification_callback:
            # Run in thread to not block watchdog
            threading.Thread(target=self.notification_callback, args=(message,)).start()

    # --- Network Sentinel ---
    def scan_ports(self):
        """Check for open listening ports"""
        open_ports = []
        for conn in psutil.net_connections(kind='inet'):
            if conn.status == 'LISTEN':
                try:
                    proc = psutil.Process(conn.pid)
                    proc_name = proc.name()
                except:
                    proc_name = "Unknown"
                
                open_ports.append(f"Port {conn.laddr.port}: {proc_name}")
        
        # Filter common safe ports (optional logic could go here)
        return "Open Ports:\n" + "\n".join(open_ports[:10]) # Limit to 10 for brevity

    # --- Lockdown Protocol ---
    def initiate_lockdown(self):
        """Emergency Lockdown: Cut Network & Lock Screen"""
        results = []
        
        # 1. Lock Screen
        try:
            subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
            results.append("✅ Screen Locked")
        except Exception as e:
            results.append(f"❌ Lock Failed: {e}")

        # 2. Disable WiFi (Requires Admin - might fail if not elevated)
        try:
            # Try generic "Wi-Fi" name
            subprocess.run('netsh interface set interface "Wi-Fi" admin=disable', shell=True)
            results.append("✅ WiFi Disconnect Signal Sent")
        except Exception as e:
            results.append(f"❌ WiFi Cut Failed: {e}")

        return "LOCKDOWN INITIATED:\n" + "\n".join(results)

    def stop(self):
        if self.observer:
            self.observer.stop()
            self.observer.join()
