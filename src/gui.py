"""
Cypher GUI Launcher
Integrates the Asyncio Agent with PySide6 UI using qasync.
"""
import sys
import asyncio
import logging
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread, Signal, QObject
import qasync

from ui.main_window import MainWindow
from agent import CypherAgent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gui")

class AgentBridge(QObject):
    """Bridge between Agent (async) and UI (Qt)"""
    user_message_received = Signal(str)
    agent_message_received = Signal(str)
    status_changed = Signal(str)
    action_executed = Signal(str)
    
    def __init__(self, window, agent):
        super().__init__()
        self.window = window
        self.agent = agent
        
        # Connect Bridge signals to UI slots
        self.user_message_received.connect(self.window.timeline.add_user_command)
        self.agent_message_received.connect(self.window.timeline.add_cypher_action)
        self.status_changed.connect(self.window.status_bar.set_status)
        self.action_executed.connect(self.window.timeline.add_cypher_action)
        
        # Connect UI signals to Agent (via Bridge method)
        self.window.command_palette.command_entered.connect(self.handle_gui_command)
        
        # Monkey patch Agent's generic status update to emit signals
        # This is a minimally invasive way to hook into the agent
        self.original_say = self.agent.say
        self.agent.say = self.intercept_say
        
        # We need to hook into the processing loop for status updates
        # For now, we'll manually emit status changes in handle_gui_command

    async def intercept_say(self, text: str, language : str = None):
        """Intercept agent speech to show in UI"""
        self.agent_message_received.emit(text)
        await self.original_say(text, language)

    def handle_gui_command(self, text):
        """Handle text input from GUI"""
        self.user_message_received.emit(text)
        self.status_changed.emit("Working on your request")
        
        # Schedule the async processing on the event loop
        asyncio.create_task(self.process_command(text))

    async def process_command(self, text):
        try:
            # Reusing the existing complex flow
            await self.agent.execute_complex_flow(text, "en-US")
            self.status_changed.emit("Listening for voice or gesture")
        except Exception as e:
            logger.error(f"Error processing command: {e}")
            self.agent_message_received.emit(f"Error: {e}")
            self.status_changed.emit("Listening for voice or gesture")
            
    def start_system_monitoring(self):
        """Start updating system stats in UI"""
        from PySide6.QtCore import QTimer
        self.stats_timer = QTimer(self.window)
        self.stats_timer.timeout.connect(self.update_system_stats)
        self.stats_timer.start(2000) # Update every 2s
        
    def update_system_stats(self):
        """Fetch stats from agent context and update UI"""
        try:
            # Try to get context from agent's context engine
            if hasattr(self.agent, 'brain') and hasattr(self.agent.brain, 'context_engine'):
                context = self.agent.brain.context_engine.get_current_context()
                stats = context.get('system_state', {})
                
                # Update UI via main thread
                if 'cpu_usage' in stats and 'memory_usage' in stats:
                    self.window.context_panel.update_system_stats(stats['cpu_usage'], stats['memory_usage'])
                    
                # Update active app
                if 'active_apps' in context and context['active_apps']:
                    app_name = context['active_apps'][0] if context['active_apps'] else "Nothing focused"
                    self.window.context_panel.update_active_app(app_name)
            else:
                # Fallback if context engine not ready
                import psutil
                self.window.context_panel.update_system_stats(psutil.cpu_percent(), psutil.virtual_memory().percent)
        except Exception as e:
            logger.warning(f"Stats update failed: {e}")

async def initialize_app():
    """Initialize UI and Agent components"""
    # 1. Setup Window
    window = MainWindow()
    window.show()
    
    # 2. Setup Agent
    agent = CypherAgent()
    
    # Initialize components
    logger.info("Initializing Agent...")
    window.status_bar.set_status("Initializing")
    
    # 3. Setup Bridge
    bridge = AgentBridge(window, agent)
    bridge.start_system_monitoring()
    
    logger.info("GUI Ready.")
    window.status_bar.set_status("Listening for voice or gesture")
    
    return window, agent, bridge

def main():
    # 1. Setup Application
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    
    # 2. Setup Loop
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)
    
    # 3. Run Loop
    try:
        with loop:
            loop.run_until_complete(initialize_app())
            loop.run_forever()
    except asyncio.CancelledError:
        pass

if __name__ == "__main__":
    main()
