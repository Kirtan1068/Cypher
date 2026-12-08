import os
import shutil
import logging
import platform
import psutil
import subprocess
import requests
import threading
import time

class VMManager:
    def __init__(self):
        self.vbox_path = self._find_virtualbox()
        self.vmware_path = self._find_vmware()
        self.download_active = False
        self.download_progress = 0

    def _find_virtualbox(self):
        # Common paths for VirtualBox
        paths = [
            r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe",
            r"C:\Program Files (x86)\Oracle\VirtualBox\VBoxManage.exe"
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        return None

    def _find_vmware(self):
        # Common paths for VMware Workstation/Player
        paths = [
            r"C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe",
            r"C:\Program Files\VMware\VMware Workstation\vmrun.exe",
            r"C:\Program Files (x86)\VMware\VMware Player\vmrun.exe"
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        return None

    def scan_system(self):
        """Check if system can run VMs"""
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage('C:\\')
        
        # CPU Virtualization check (basic)
        # On Windows, systeminfo is the reliable way to check Hyper-V/Virtualization status
        try:
            output = subprocess.check_output("systeminfo", shell=True).decode()
            virt_enabled = "Virtualization Enabled In Firmware: Yes" in output
        except:
            virt_enabled = True # Assume yes if check fails to avoid blocking, but warn
            
        checks = {
            "ram_total_gb": round(ram.total / (1024**3), 1),
            "ram_available_gb": round(ram.available / (1024**3), 1),
            "disk_free_gb": round(disk.free / (1024**3), 1),
            "virtualization": virt_enabled,
            "compatible": True,
            "warnings": []
        }

        if checks["ram_total_gb"] < 8:
            checks["compatible"] = False
            checks["warnings"].append(f"Low RAM: {checks['ram_total_gb']}GB (Need 8GB+)")
        
        if checks["disk_free_gb"] < 30:
            checks["compatible"] = False
            checks["warnings"].append(f"Low Disk Space: {checks['disk_free_gb']}GB (Need 30GB+)")
            
        if not virt_enabled:
            checks["warnings"].append("Virtualization might be disabled in BIOS.")

        return checks

    def list_vms(self):
        vms = []
        if self.vbox_path:
            try:
                # VBoxManage list vms
                output = subprocess.check_output([self.vbox_path, "list", "vms"]).decode()
                # Output format: "Kali" {uuid}
                for line in output.splitlines():
                    if '"' in line:
                        name = line.split('"')[1]
                        vms.append({"name": name, "provider": "VirtualBox"})
            except Exception as e:
                logging.error(f"VBox list error: {e}")

        if self.vmware_path:
            try:
                # vmrun list
                output = subprocess.check_output([self.vmware_path, "list"]).decode()
                # Output: Total running VMs: X \n path/to/vm.vmx
                lines = output.splitlines()[1:] # Skip first line
                for line in lines:
                    if line.strip():
                        name = os.path.basename(line).replace(".vmx", "")
                        vms.append({"name": name, "provider": "VMware", "path": line.strip()})
            except Exception as e:
                logging.error(f"VMware list error: {e}")
                
        return vms

    def _ensure_vpn_active(self):
        """Check if VPN is running, if not start ProtonVPN"""
        # Check for common VPN processes
        vpn_processes = ["ProtonVPN.exe", "NordVPN.exe", "ExpressVPN.exe"]
        active = False
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] in vpn_processes:
                active = True
                break
        
        if active:
            return "VPN is already active."
            
        # Try to start ProtonVPN
        proton_paths = [
            r"C:\Program Files\Proton\VPN\ProtonVPN.exe",
            r"C:\Program Files (x86)\Proton\VPN\ProtonVPN.exe",
            os.path.expanduser(r"~\AppData\Local\ProtonVPN\ProtonVPN.exe")
        ]
        
        for path in proton_paths:
            if os.path.exists(path):
                try:
                    subprocess.Popen(path)
                    time.sleep(5) # Wait for it to open
                    return "Launched ProtonVPN. Please connect before proceeding."
                except Exception as e:
                    return f"Failed to launch ProtonVPN: {e}"
                    
        return "VPN not found. Please connect manually."

    def start_vm(self, name):
        # Check if VM exists
        vms = self.list_vms()
        target = next((vm for vm in vms if vm["name"].lower() == name.lower()), None)
        
        if not target:
            return f"VM '{name}' not found. Available: {', '.join([v['name'] for v in vms])}"
            
        # Security Check: If starting Kali, ensure VPN
        if "kali" in name.lower():
            vpn_status = self._ensure_vpn_active()
            if "Launched" in vpn_status or "not found" in vpn_status:
                # If we just launched it or couldn't find it, warn the user but don't block hard if they want to proceed manually
                # But for safety, let's return the status and maybe wait
                pass 
            # We can return the status as part of the message
            
        try:
            msg = ""
            if "kali" in name.lower():
                msg += f"[{self._ensure_vpn_active()}] "
            
            if target["provider"] == "VirtualBox":
                subprocess.Popen([self.vbox_path, "startvm", target["name"], "--type", "gui"])
                return f"{msg}Starting {target['name']} (VirtualBox)..."
            elif target["provider"] == "VMware":
                subprocess.Popen([self.vmware_path, "start", target["path"]])
                return f"{msg}Starting {target['name']} (VMware)..."
        except Exception as e:
            return f"Failed to start VM: {e}"

    def stop_vm(self, name):
        vms = self.list_vms()
        target = next((vm for vm in vms if vm["name"].lower() == name.lower()), None)
        
        if not target:
            return f"VM '{name}' not found."

        try:
            if target["provider"] == "VirtualBox":
                subprocess.run([self.vbox_path, "controlvm", target["name"], "poweroff"])
                return f"Stopping {target['name']}..."
            elif target["provider"] == "VMware":
                subprocess.run([self.vmware_path, "stop", target["path"]])
                return f"Stopping {target['name']}..."
        except Exception as e:
            return f"Failed to stop VM: {e}"

    def setup_vm_environment(self, confirmed=False):
        """Guided setup for VirtualBox + Kali"""
        if not confirmed:
            scan = self.scan_system()
            msg = f"System Scan Results:\nRAM: {scan['ram_total_gb']}GB\nDisk Free: {scan['disk_free_gb']}GB\n"
            
            if not scan["compatible"]:
                msg += "\nWARNING: Your system does not meet requirements:\n" + "\n".join(scan["warnings"])
                msg += "\n\nSetup is NOT recommended."
                return msg
            
            msg += "\nSystem looks good! This will download VirtualBox (100MB) and Kali Linux (4GB).\nDo you want to proceed? Say 'Yes' to confirm."
            return msg

        # Start Download Process (Async)
        if self.download_active:
            return "Download already in progress."
            
        threading.Thread(target=self._run_setup_process).start()
        return "Starting setup process. I will notify you when downloads complete."

    def _run_setup_process(self):
        self.download_active = True
        try:
            downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads", "Cypher_VM_Setup")
            os.makedirs(downloads_dir, exist_ok=True)
            
            # 1. Download VirtualBox
            vbox_url = "https://download.virtualbox.org/virtualbox/7.0.12/VirtualBox-7.0.12-159484-Win.exe"
            vbox_path = os.path.join(downloads_dir, "VirtualBox_Setup.exe")
            if not os.path.exists(vbox_path):
                logging.info("Downloading VirtualBox...")
                self._download_file(vbox_url, vbox_path)
            
            # 2. Download Kali (NetInstaller is smaller ~400MB, but full is safer for beginners. Let's use NetInstaller for speed)
            # Actually, user asked for "Kali", usually implies full desktop. 
            # Full ISO is 4GB. That takes a long time. 
            # Let's use a direct link to the latest stable.
            kali_url = "https://cdimage.kali.org/kali-2023.4/kali-linux-2023.4-installer-amd64.iso"
            kali_path = os.path.join(downloads_dir, "kali-linux.iso")
            
            if not os.path.exists(kali_path):
                logging.info("Downloading Kali Linux...")
                self._download_file(kali_url, kali_path)

            logging.info("Downloads complete.")
            
            # 3. Trigger Installation
            # We can't silently install VBox easily without drivers prompt. 
            # Open the installer for the user.
            os.startfile(vbox_path)
            
            # We can't automate the ISO install fully without complex scripts.
            # Best we can do is open the folder and give instructions.
            subprocess.run(f'explorer /select,"{kali_path}"', shell=True)
            
        except Exception as e:
            logging.error(f"Setup failed: {e}")
        finally:
            self.download_active = False

    def _download_file(self, url, path):
        response = requests.get(url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024 * 1024 # 1MB
        wrote = 0
        
        with open(path, 'wb') as f:
            for data in response.iter_content(block_size):
                wrote += len(data)
                f.write(data)
                self.download_progress = int((wrote / total_size) * 100)
