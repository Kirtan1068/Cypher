"""
Cypher Main Application
Simplified single-process version without LiveKit
"""
import sys
import os
import traceback
import datetime
import logging
import asyncio
from pathlib import Path
from dotenv import load_dotenv

from PySide6.QtWidgets import QApplication, QMessageBox
from qasync import QEventLoop

from ui.window import MascotWindow

# Setup Global Crash Logging
def log_crash(exctype, value, tb):
    if issubclass(exctype, KeyboardInterrupt):
        sys.__excepthook__(exctype, value, tb)
        return
    crash_file = "crash_log.txt"
    with open(crash_file, "a") as f:
        f.write(f"\n--- CRASH REPORT {datetime.datetime.now()} ---\n")
        traceback.print_exception(exctype, value, tb, file=f)
    logging.critical("Uncaught Exception", exc_info=(exctype, value, tb))
sys.excepthook = log_crash

async def run_agent(window):
    """Run the agent in the same process"""
    try:
        # Import agent
        from agent import CypherAgent
        
        # Create and start agent
        agent = CypherAgent()
        
        # Monitor agent IPC messages (simulated via print statements)
        # The agent will print IPC messages that we can capture
        await agent.start()
        
    except Exception as e:
        logging.error(f"Agent error: {e}")
        QMessageBox.critical(None, "Agent Error", f"Agent failed: {e}")

def run_cypher():
    # Setup Logging
    config_dir = Path.home() / ".cypher"
    config_dir.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler(sys.stdout)])

    # Load .env from project root
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)

    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    app = QApplication(sys.argv)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = MascotWindow()
    window.show()

    # Start agent in background
    agent_task = loop.create_task(run_agent(window))
    
    def cleanup():
        logging.info("Shutting down Cypher...")
        if not agent_task.done():
            agent_task.cancel()
        logging.info("Goodbye.")
    
    app.aboutToQuit.connect(cleanup)
    
    try:
        loop.run_forever()
    except KeyboardInterrupt:
        pass
    finally:
        cleanup()

if __name__ == "__main__":
    run_cypher()
