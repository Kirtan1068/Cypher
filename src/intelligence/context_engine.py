"""
Context Engine - Activity Detection & Proactive Intelligence
Understands user's current context and provides proactive suggestions.
"""
import logging
import psutil
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from pathlib import Path
import json

logger = logging.getLogger("context-engine")

class ContextEngine:
    """Understands user context and provides proactive intelligence"""
    
    def __init__(self, knowledge_base=None):
        self.knowledge_base = knowledge_base
        self.context_history = []
        self.patterns_file = Path.home() / ".cypher" / "context_patterns.json"
        self.patterns_file.parent.mkdir(parents=True, exist_ok=True)
        self.learned_patterns = self._load_patterns()
    
    def get_current_context(self) -> Dict[str, Any]:
        """Get current user context"""
        context = {
            "timestamp": datetime.now().isoformat(),
            "time_of_day": self._get_time_of_day(),
            "active_apps": self._get_active_apps(),
            "system_state": self._get_system_state(),
            "activity": self._detect_activity()
        }
        
        # Store in history
        self.context_history.append(context)
        
        # Keep only last 100 contexts
        if len(self.context_history) > 100:
            self.context_history = self.context_history[-100:]
        
        return context
    
    def _get_time_of_day(self) -> str:
        """Determine time of day"""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 22:
            return "evening"
        else:
            return "night"
    
    def _get_active_apps(self) -> List[str]:
        """Get currently running applications"""
        active_apps = []
        
        try:
            for proc in psutil.process_iter(['name']):
                try:
                    name = proc.info['name']
                    if name and not name.startswith('System'):
                        active_apps.append(name)
                except:
                    continue
        except Exception as e:
            logger.error(f"Error getting active apps: {e}")
        
        # Return unique apps
        return list(set(active_apps))
    
    def _get_system_state(self) -> Dict[str, Any]:
        """Get current system state"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            return {
                "cpu_usage": cpu_percent,
                "memory_usage": memory.percent,
                "battery": self._get_battery_status()
            }
        except Exception as e:
            logger.error(f"Error getting system state: {e}")
            return {}
    
    def _get_battery_status(self) -> Optional[Dict[str, Any]]:
        """Get battery status if available"""
        try:
            battery = psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "plugged_in": battery.power_plugged,
                    "time_left": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None
                }
        except:
            pass
        return None
    
    def _detect_activity(self) -> str:
        """Detect what user is likely doing"""
        active_apps = self._get_active_apps()
        
        # Simple heuristics
        app_names_lower = [app.lower() for app in active_apps]
        
        if any('code' in app or 'visual studio' in app for app in app_names_lower):
            return "coding"
        elif any('chrome' in app or 'firefox' in app or 'edge' in app for app in app_names_lower):
            return "browsing"
        elif any('word' in app or 'excel' in app or 'powerpoint' in app for app in app_names_lower):
            return "document_editing"
        elif any('spotify' in app or 'vlc' in app or 'media' in app for app in app_names_lower):
            return "media_consumption"
        elif any('teams' in app or 'zoom' in app or 'slack' in app for app in app_names_lower):
            return "communication"
        else:
            return "general"
    
    def get_proactive_suggestions(self) -> List[str]:
        """Generate proactive suggestions based on context"""
        suggestions = []
        context = self.get_current_context()
        
        # Time-based suggestions
        time_of_day = context["time_of_day"]
        hour = datetime.now().hour
        
        if time_of_day == "morning" and hour == 9:
            suggestions.append("Good morning! Would you like me to summarize your calendar for today?")
        
        if time_of_day == "afternoon" and hour == 15:
            # Check if user has been working for a while
            if self._has_been_active_for(hours=3):
                suggestions.append("You've been working for 3 hours. Time for a break?")
        
        if time_of_day == "evening" and hour == 18:
            suggestions.append("End of workday. Would you like me to summarize what you accomplished?")
        
        # Activity-based suggestions
        activity = context["activity"]
        
        if activity == "coding":
            suggestions.append("I notice you're coding. Need help with documentation or testing?")
        elif activity == "browsing":
            suggestions.append("Researching something? I can help gather and summarize information.")
        
        # System state suggestions
        system_state = context.get("system_state", {})
        battery = system_state.get("battery")
        
        if battery and not battery["plugged_in"] and battery["percent"] < 20:
            suggestions.append("⚠️ Battery low ({}%). Consider plugging in.".format(battery["percent"]))
        
        if system_state.get("cpu_usage", 0) > 90:
            suggestions.append("⚠️ High CPU usage detected. Should I check which apps are consuming resources?")
        
        # Pattern-based suggestions
        pattern_suggestions = self._get_pattern_suggestions(context)
        suggestions.extend(pattern_suggestions)
        
        return suggestions
    
    def _has_been_active_for(self, hours: int) -> bool:
        """Check if user has been active for specified hours"""
        if len(self.context_history) < 2:
            return False
        
        first_context = self.context_history[0]
        first_time = datetime.fromisoformat(first_context["timestamp"])
        
        return (datetime.now() - first_time) >= timedelta(hours=hours)
    
    def learn_workflow(self, workflow_name: str, steps: List[str]):
        """Learn a multi-step workflow"""
        workflow = {
            "name": workflow_name,
            "steps": steps,
            "learned_at": datetime.now().isoformat(),
            "usage_count": 0
        }
        
        if "workflows" not in self.learned_patterns:
            self.learned_patterns["workflows"] = []
        
        self.learned_patterns["workflows"].append(workflow)
        self._save_patterns()
        
        logger.info(f"Learned workflow: {workflow_name}")
    
    def get_workflow(self, workflow_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a learned workflow"""
        workflows = self.learned_patterns.get("workflows", [])
        
        for workflow in workflows:
            if workflow["name"].lower() == workflow_name.lower():
                return workflow
        
        return None
    
    def record_pattern(self, pattern_type: str, data: Any):
        """Record a user behavior pattern"""
        if pattern_type not in self.learned_patterns:
            self.learned_patterns[pattern_type] = []
        
        pattern = {
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        
        self.learned_patterns[pattern_type].append(pattern)
        
        # Keep only recent patterns (last 100)
        if len(self.learned_patterns[pattern_type]) > 100:
            self.learned_patterns[pattern_type] = self.learned_patterns[pattern_type][-100:]
        
        self._save_patterns()
    
    def _get_pattern_suggestions(self, context: Dict[str, Any]) -> List[str]:
        """Get suggestions based on learned patterns"""
        suggestions = []
        
        # Check for recurring workflows
        workflows = self.learned_patterns.get("workflows", [])
        
        current_hour = datetime.now().hour
        current_day = datetime.now().strftime("%A")
        
        # Example: If user usually runs a workflow at this time
        for workflow in workflows:
            # Simple heuristic: suggest workflows used before
            if workflow.get("usage_count", 0) > 3:
                suggestions.append(f"You often run '{workflow['name']}' workflow. Run it now?")
                break  # Only suggest one workflow
        
        return suggestions
    
    def _load_patterns(self) -> Dict[str, Any]:
        """Load learned patterns from disk"""
        if self.patterns_file.exists():
            try:
                with open(self.patterns_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading patterns: {e}")
        
        return {}
    
    def _save_patterns(self):
        """Save learned patterns to disk"""
        try:
            with open(self.patterns_file, 'w') as f:
                json.dump(self.learned_patterns, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving patterns: {e}")
    
    def get_context_summary(self) -> str:
        """Get a human-readable context summary"""
        context = self.get_current_context()
        
        summary_parts = [
            f"Time: {context['time_of_day']}",
            f"Activity: {context['activity']}",
            f"Active apps: {len(context['active_apps'])}"
        ]
        
        system_state = context.get("system_state", {})
        if system_state:
            summary_parts.append(f"CPU: {system_state.get('cpu_usage', 0):.1f}%")
            summary_parts.append(f"Memory: {system_state.get('memory_usage', 0):.1f}%")
        
        return " | ".join(summary_parts)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    engine = ContextEngine()
    context = engine.get_current_context()
    print(f"Current Context: {engine.get_context_summary()}")
    
    suggestions = engine.get_proactive_suggestions()
    if suggestions:
        print(f"\nSuggestions:")
        for suggestion in suggestions:
            print(f"  - {suggestion}")
