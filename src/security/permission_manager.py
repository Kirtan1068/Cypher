"""
Permission Manager - Security & Privacy Controls
Manages user permissions for sensitive operations and maintains audit logs.
"""
import logging
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

logger = logging.getLogger("permission-manager")

class PermissionLevel(Enum):
    """Permission levels for different operations"""
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"

class PermissionManager:
    """Manages permissions and audit logging for Cypher"""
    
    def __init__(self):
        self.config_dir = Path.home() / ".cypher" / "security"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.permissions_file = self.config_dir / "permissions.json"
        self.audit_log_file = self.config_dir / "audit.log"
        
        self.permissions = self._load_permissions()
        self.default_permissions = self._get_default_permissions()
    
    def _get_default_permissions(self) -> Dict[str, str]:
        """Get default permission settings"""
        return {
            # File operations
            "file_read": PermissionLevel.ALLOW.value,
            "file_write": PermissionLevel.ASK.value,
            "file_delete": PermissionLevel.ASK.value,
            
            # System operations
            "app_launch": PermissionLevel.ALLOW.value,
            "app_close": PermissionLevel.ASK.value,
            "system_command": PermissionLevel.ASK.value,
            "shutdown": PermissionLevel.ASK.value,
            
            # Network operations
            "web_navigate": PermissionLevel.ALLOW.value,
            "web_download": PermissionLevel.ASK.value,
            "api_call": PermissionLevel.ALLOW.value,
            
            # Privacy
            "camera_access": PermissionLevel.ASK.value,
            "microphone_access": PermissionLevel.ALLOW.value,
            "location_access": PermissionLevel.DENY.value,
            
            # Data
            "data_collection": PermissionLevel.ALLOW.value,
            "data_export": PermissionLevel.ASK.value,
            "data_delete": PermissionLevel.ASK.value
        }
    
    def check_permission(self, operation: str, details: Dict[str, Any] = None) -> bool:
        """Check if operation is permitted"""
        permission = self.permissions.get(operation, PermissionLevel.ASK.value)
        
        # Log the permission check
        self._audit_log("permission_check", {
            "operation": operation,
            "permission": permission,
            "details": details,
            "granted": permission == PermissionLevel.ALLOW.value
        })
        
        if permission == PermissionLevel.ALLOW.value:
            return True
        elif permission == PermissionLevel.DENY.value:
            logger.warning(f"Permission denied for: {operation}")
            return False
        else:  # ASK
            # In a real implementation, would prompt user
            # For now, log and allow
            logger.info(f"Permission requested for: {operation}")
            return True
    
    def request_permission(self, operation: str, reason: str) -> bool:
        """Request permission from user with reason"""
        logger.info(f"Permission requested: {operation} - {reason}")
        
        # Log the request
        self._audit_log("permission_request", {
            "operation": operation,
            "reason": reason
        })
        
        # In a real implementation, would show UI prompt
        # For now, check existing permission
        return self.check_permission(operation)
    
    def set_permission(self, operation: str, level: PermissionLevel):
        """Set permission level for an operation"""
        self.permissions[operation] = level.value
        self._save_permissions()
        
        logger.info(f"Permission updated: {operation} = {level.value}")
    
    def get_permission(self, operation: str) -> str:
        """Get current permission level for operation"""
        return self.permissions.get(operation, self.default_permissions.get(operation, PermissionLevel.ASK.value))
    
    def reset_permissions(self):
        """Reset all permissions to defaults"""
        self.permissions = self.default_permissions.copy()
        self._save_permissions()
        logger.info("Permissions reset to defaults")
    
    def _audit_log(self, event_type: str, data: Dict[str, Any]):
        """Log an event to audit log"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "data": data
        }
        
        try:
            with open(self.audit_log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error writing audit log: {e}")
    
    def get_audit_log(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve recent audit log entries"""
        if not self.audit_log_file.exists():
            return []
        
        entries = []
        try:
            with open(self.audit_log_file, 'r') as f:
                lines = f.readlines()
                
            # Get last N lines
            for line in lines[-limit:]:
                try:
                    entry = json.loads(line.strip())
                    entries.append(entry)
                except:
                    continue
        except Exception as e:
            logger.error(f"Error reading audit log: {e}")
        
        return entries
    
    def clear_audit_log(self):
        """Clear the audit log"""
        try:
            if self.audit_log_file.exists():
                self.audit_log_file.unlink()
            logger.info("Audit log cleared")
        except Exception as e:
            logger.error(f"Error clearing audit log: {e}")
    
    def add_privacy_exclusion(self, path: str):
        """Add a path to privacy exclusions (won't be indexed)"""
        if "privacy_exclusions" not in self.permissions:
            self.permissions["privacy_exclusions"] = []
        
        if path not in self.permissions["privacy_exclusions"]:
            self.permissions["privacy_exclusions"].append(path)
            self._save_permissions()
            logger.info(f"Added privacy exclusion: {path}")
    
    def remove_privacy_exclusion(self, path: str):
        """Remove a path from privacy exclusions"""
        if "privacy_exclusions" in self.permissions:
            if path in self.permissions["privacy_exclusions"]:
                self.permissions["privacy_exclusions"].remove(path)
                self._save_permissions()
                logger.info(f"Removed privacy exclusion: {path}")
    
    def get_privacy_exclusions(self) -> List[str]:
        """Get list of privacy-excluded paths"""
        return self.permissions.get("privacy_exclusions", [])
    
    def _load_permissions(self) -> Dict[str, Any]:
        """Load permissions from disk"""
        if self.permissions_file.exists():
            try:
                with open(self.permissions_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading permissions: {e}")
        
        # Return defaults if file doesn't exist
        return self._get_default_permissions()
    
    def _save_permissions(self):
        """Save permissions to disk"""
        try:
            with open(self.permissions_file, 'w') as f:
                json.dump(self.permissions, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving permissions: {e}")
    
    def get_permissions_summary(self) -> Dict[str, Any]:
        """Get summary of current permissions"""
        summary = {
            "total_permissions": len(self.permissions),
            "allow_count": sum(1 for v in self.permissions.values() if isinstance(v, str) and v == PermissionLevel.ALLOW.value),
            "ask_count": sum(1 for v in self.permissions.values() if isinstance(v, str) and v == PermissionLevel.ASK.value),
            "deny_count": sum(1 for v in self.permissions.values() if isinstance(v, str) and v == PermissionLevel.DENY.value),
            "privacy_exclusions": len(self.get_privacy_exclusions())
        }
        return summary

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    pm = PermissionManager()
    
    # Test permission check
    can_delete = pm.check_permission("file_delete", {"path": "/test/file.txt"})
    print(f"Can delete file: {can_delete}")
    
    # Get summary
    summary = pm.get_permissions_summary()
    print(f"Permissions Summary: {summary}")
    
    # Get recent audit log
    log = pm.get_audit_log(limit=5)
    print(f"Recent audit entries: {len(log)}")
