"""
Action Mapper - Direct Intent to Action Mapping
Maps classified intents directly to actions without LLM processing.
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger("action-mapper")

class ActionMapper:
    """Maps intents to executable actions"""
    
    def __init__(self):
        self.action_handlers = self._build_handlers()
    
    def _build_handlers(self) -> Dict[str, callable]:
        """Build action handler functions"""
        return {
            # System Control
            "start_vision": lambda params: ("start_vision", {}),
            "stop_vision": lambda params: ("stop_vision", {}),
            
            # App Control
            "open_app": lambda params: ("open_app", {"name": params.get("name", "")}),
            "close_app": lambda params: ("close_app", {"name": params.get("name", "")}),
            
            # Media Control
            "media_control": lambda params: ("media_control", {"command": params.get("command", "play")}),
            
            # File Operations
            "search_file": lambda params: ("search_file", {"filename": params.get("filename", "")}),
            "organize_files": lambda params: self._map_organize_files(params),
            
            # Time Queries
            "get_time": lambda params: ("none", {}),  # Handled by response templates
            
            # Conversation
            "greeting": lambda params: ("none", {}),
            "acknowledgment": lambda params: ("none", {}),
            "status_query": lambda params: ("none", {}),
            
            # System Info
            "list_apps": lambda params: ("list_apps", {}),
            "system_info": lambda params: ("system_info", {"type": params.get("type", "cpu")}),
        }
    
    def map(self, intent_action: str, intent_params: Dict[str, Any]) -> tuple:
        """Map intent to executable action"""
        handler = self.action_handlers.get(intent_action)
        
        if handler:
            try:
                action, params = handler(intent_params)
                logger.info(f"Mapped {intent_action} → {action}")
                return action, params
            except Exception as e:
                logger.error(f"Error mapping intent {intent_action}: {e}")
                return "none", {}
        
        logger.warning(f"No handler for intent action: {intent_action}")
        return "none", {}
    
    def _map_organize_files(self, params: Dict[str, Any]) -> tuple:
        """Map organize files intent with path resolution"""
        path = params.get("path", "")
        
        # Resolve common folder names
        path_mapping = {
            "downloads": "~/Downloads",
            "desktop": "~/Desktop",
            "documents": "~/Documents",
        }
        
        resolved_path = path_mapping.get(path.lower(), path)
        
        return ("organize_files", {"path": resolved_path, "strategy": "type"})

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    mapper = ActionMapper()
    
    # Test mappings
    test_cases = [
        ("start_vision", {}),
        ("open_app", {"name": "chrome"}),
        ("media_control", {"command": "play"}),
        ("organize_files", {"path": "downloads"}),
    ]
    
    for intent_action, intent_params in test_cases:
        action, params = mapper.map(intent_action, intent_params)
        print(f"{intent_action} → {action} {params}")
