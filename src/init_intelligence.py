"""
System Intelligence Initializer
Performs initial system scan and builds knowledge base on first run.
"""
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from intelligence.system_scanner import SystemScanner
from intelligence.knowledge_base import KnowledgeBase

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger("init-intelligence")

def initialize_system_intelligence():
    """Initialize system intelligence by scanning and indexing the device"""
    logger.info("=" * 60)
    logger.info("Cypher System Intelligence Initialization")
    logger.info("=" * 60)
    
    # Create scanner and knowledge base
    scanner = SystemScanner()
    kb = KnowledgeBase()
    
    # Check if we need to do a full scan
    existing_summary = kb.get_system_summary()
    
    if existing_summary.get("applications", {}).get("count", 0) == 0:
        logger.info("No existing knowledge found. Performing full system scan...")
        logger.info("This may take a few minutes...")
        
        # Perform full scan
        scan_results = scanner.full_scan()
        
        # Store in knowledge base
        kb.store_applications(scan_results["applications"])
        kb.store_file_index(scan_results["files"])
        kb.store_hardware_profile(scan_results["hardware"])
        
        logger.info("✓ System scan complete!")
    else:
        logger.info("Existing knowledge found. Skipping full scan.")
        logger.info("To force a rescan, delete ~/.cypher/knowledge/")
    
    # Display summary
    summary = kb.get_system_summary()
    logger.info("\n" + "=" * 60)
    logger.info("System Knowledge Summary:")
    logger.info("=" * 60)
    logger.info(f"Applications: {summary['applications']['count']}")
    logger.info(f"Files Indexed: {summary['files']['count']}")
    logger.info(f"OS: {summary['hardware']['os']}")
    logger.info(f"CPU Cores: {summary['hardware']['cpu_cores']}")
    logger.info(f"Memory: {summary['hardware']['memory_gb']} GB")
    logger.info("=" * 60)
    
    logger.info("\n✓ Cypher is now aware of your system!")
    logger.info("You can now use commands like:")
    logger.info("  - 'Open my code editor'")
    logger.info("  - 'Find my Python files'")
    logger.info("  - 'What apps do I have installed?'")
    logger.info("=" * 60)

if __name__ == "__main__":
    try:
        initialize_system_intelligence()
    except KeyboardInterrupt:
        logger.info("\nInitialization cancelled by user")
    except Exception as e:
        logger.error(f"Error during initialization: {e}")
        import traceback
        traceback.print_exc()
