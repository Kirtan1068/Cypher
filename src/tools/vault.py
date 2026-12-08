import os
import json
import logging
from cryptography.fernet import Fernet
from dotenv import load_dotenv

class Vault:
    def __init__(self):
        # Load environment variables
        load_dotenv()
        
        # Get or Create Key
        self.key = os.environ.get("CYPHER_VAULT_KEY")
        if not self.key:
            self.key = Fernet.generate_key().decode()
            # Save to .env
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            env_path = os.path.join(base_dir, ".env")
            with open(env_path, "a") as f:
                f.write(f"\nCYPHER_VAULT_KEY={self.key}")
            os.environ["CYPHER_VAULT_KEY"] = self.key
            logging.info("Generated new Vault Key.")
            
        self.cipher = Fernet(self.key.encode())
        
        # Data File
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        os.makedirs(self.data_dir, exist_ok=True)
        self.vault_file = os.path.join(self.data_dir, "vault.json")
        
        self._load_vault()

    def _load_vault(self):
        if not os.path.exists(self.vault_file):
            self.data = {}
        else:
            try:
                with open(self.vault_file, 'r') as f:
                    self.data = json.load(f)
            except:
                self.data = {}

    def _save_vault(self):
        with open(self.vault_file, 'w') as f:
            json.dump(self.data, f, indent=4)

    def save_password(self, service, password):
        try:
            encrypted = self.cipher.encrypt(password.encode()).decode()
            self.data[service.lower()] = encrypted
            self._save_vault()
            return f"Password for {service} saved securely."
        except Exception as e:
            return f"Failed to save password: {e}"

    def get_password(self, service):
        try:
            encrypted = self.data.get(service.lower())
            if not encrypted:
                return None
            decrypted = self.cipher.decrypt(encrypted.encode()).decode()
            return decrypted
        except Exception as e:
            logging.error(f"Decryption failed: {e}")
            return None

    def list_services(self):
        return list(self.data.keys())
