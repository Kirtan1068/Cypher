"""
Response Templates - Canned Responses for Fast Replies
Provides pre-defined responses for common interactions without LLM generation.
"""
import random
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger("response-templates")

class ResponseTemplates:
    """Manages canned responses for fast replies"""
    
    def __init__(self):
        self.templates = self._build_templates()
    
    def _build_templates(self) -> Dict[str, Any]:
        """Build response templates"""
        return {
            # Greetings
            "greeting": [
                "Hello! How can I help you?",
                "Hi there! What can I do for you?",
                "Hey! I'm here to assist.",
                "Greetings! Ready to help."
            ],
            
            # Acknowledgments
            "acknowledgment": [
                "You're welcome!",
                "Happy to help!",
                "Anytime!",
                "My pleasure!"
            ],
            
            # Status Queries
            "status_query": [
                "I'm functioning perfectly. All systems operational.",
                "Running smoothly! Ready to assist.",
                "All systems green. How can I help?",
                "Operating at full capacity!"
            ],
            
            # System Control
            "camera_started": "Camera started. I'm watching.",
            "camera_stopped": "Camera stopped.",
            "vision_started": "Vision system activated.",
            "vision_stopped": "Vision system deactivated.",
            
            # App Control
            "app_opened": "Opened {app_name}.",
            "app_closed": "Closed {app_name}.",
            "app_not_found": "I couldn't find {app_name}. Could you be more specific?",
            
            # Media Control
            "media_play": "Playing.",
            "media_pause": "Paused.",
            "media_stop": "Stopped.",
            "media_next": "Next track.",
            "media_previous": "Previous track.",
            "volume_up": "Volume increased.",
            "volume_down": "Volume decreased.",
            
            # File Operations
            "file_found": "Found {count} file(s) matching '{query}'.",
            "file_not_found": "No files found matching '{query}'.",
            "files_organized": "Organized {count} files in {path}.",
            
            # Confirmations
            "done": [
                "Done.",
                "Completed.",
                "All set.",
                "Finished."
            ],
            
            # Errors
            "error_generic": "Sorry, I encountered an error. Please try again.",
            "error_not_understood": "I didn't quite understand that. Could you rephrase?",
            
            # Time & Date
            "time_response": "It's {time}.",
            "date_response": "Today is {date}.",
        }
    
    def get(self, template_key: str, **kwargs) -> str:
        """Get a response from template"""
        template = self.templates.get(template_key)
        
        if template is None:
            logger.warning(f"No template found for: {template_key}")
            return "I'm listening."
        
        # Handle list templates (random selection)
        if isinstance(template, list):
            template = random.choice(template)
        
        # Format with kwargs
        try:
            response = template.format(**kwargs)
            logger.debug(f"Template {template_key} → '{response}'")
            return response
        except KeyError as e:
            logger.error(f"Missing template parameter: {e}")
            return template
    
    def get_time_response(self) -> str:
        """Get current time response"""
        now = datetime.now()
        time_str = now.strftime("%I:%M %p")
        return self.get("time_response", time=time_str)
    
    def get_date_response(self) -> str:
        """Get current date response"""
        now = datetime.now()
        date_str = now.strftime("%A, %B %d, %Y")
        return self.get("date_response", date=date_str)
    
    def get_action_response(self, action: str, params: Dict[str, Any] = None, result: Any = None) -> str:
        """Get response for an action"""
        params = params or {}
        
        # Map actions to templates
        action_templates = {
            "start_vision": "camera_started",
            "stop_vision": "camera_stopped",
            "open_app": "app_opened",
            "close_app": "app_closed",
            "media_control": self._get_media_template(params.get("command", "play")),
            "search_file": self._get_file_search_template(result),
            "organize_files": "files_organized",
        }
        
        template_key = action_templates.get(action, "done")
        
        # Handle special cases
        if action == "open_app" or action == "close_app":
            return self.get(template_key, app_name=params.get("name", "application"))
        elif action == "organize_files":
            return self.get(template_key, count=result or 0, path=params.get("path", "folder"))
        elif isinstance(template_key, str):
            return self.get(template_key)
        else:
            return template_key
    
    def _get_media_template(self, command: str) -> str:
        """Get media control template"""
        media_map = {
            "play": "media_play",
            "pause": "media_pause",
            "stop": "media_stop",
            "next": "media_next",
            "previous": "media_previous",
            "volume_up": "volume_up",
            "volume_down": "volume_down",
        }
        return media_map.get(command, "done")
    
    def _get_file_search_template(self, result: Any) -> str:
        """Get file search result template"""
        if result and hasattr(result, '__len__') and len(result) > 0:
            return f"Found {len(result)} file(s)."
        return "No files found."

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    templates = ResponseTemplates()
    
    # Test templates
    print(templates.get("greeting"))
    print(templates.get("app_opened", app_name="Chrome"))
    print(templates.get_time_response())
    print(templates.get_date_response())
    print(templates.get_action_response("start_vision"))
