"""
Knowledge Base - Persistent Storage for Device Intelligence
Stores and retrieves system knowledge using vector database and structured storage.
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import hashlib

logger = logging.getLogger("knowledge-base")

class KnowledgeBase:
    """Manages persistent storage of device knowledge"""
    
    def __init__(self, storage_dir: Optional[Path] = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".cypher" / "knowledge"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Qdrant for vector storage
        self.vector_db_path = self.storage_dir / "vectors"
        self.vector_db_path.mkdir(exist_ok=True)
        
        try:
            self.qdrant = QdrantClient(path=str(self.vector_db_path))
            self._init_collections()
        except Exception as e:
            logger.error(f"Error initializing vector database: {e}")
            self.qdrant = None
        
        # JSON storage for structured data
        self.apps_file = self.storage_dir / "applications.json"
        self.files_file = self.storage_dir / "file_index.json"
        self.hardware_file = self.storage_dir / "hardware.json"
        self.patterns_file = self.storage_dir / "user_patterns.json"
    
    def _init_collections(self):
        """Initialize Qdrant collections"""
        collections = ["applications", "files", "knowledge"]
        
        for collection in collections:
            try:
                self.qdrant.get_collection(collection)
            except:
                # Create collection if it doesn't exist
                self.qdrant.create_collection(
                    collection_name=collection,
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE)
                )
                logger.info(f"Created collection: {collection}")
    
    def store_applications(self, apps: List[Dict[str, Any]]):
        """Store application data"""
        try:
            with open(self.apps_file, 'w') as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "count": len(apps),
                    "applications": apps
                }, f, indent=2)
            logger.info(f"Stored {len(apps)} applications")
        except Exception as e:
            logger.error(f"Error storing applications: {e}")
    
    def get_applications(self) -> List[Dict[str, Any]]:
        """Retrieve all applications"""
        if self.apps_file.exists():
            try:
                with open(self.apps_file, 'r') as f:
                    data = json.load(f)
                    return data.get("applications", [])
            except Exception as e:
                logger.error(f"Error loading applications: {e}")
        return []
    
    def find_application(self, query: str) -> Optional[Dict[str, Any]]:
        """Find application by name (fuzzy match)"""
        apps = self.get_applications()
        query_lower = query.lower()
        
        # Exact match first
        for app in apps:
            if app.get("name", "").lower() == query_lower:
                return app
        
        # Partial match
        for app in apps:
            if query_lower in app.get("name", "").lower():
                return app
        
        return None
    
    def store_file_index(self, files: List[Dict[str, Any]]):
        """Store file index"""
        try:
            with open(self.files_file, 'w') as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "count": len(files),
                    "files": files
                }, f, indent=2)
            logger.info(f"Stored index of {len(files)} files")
        except Exception as e:
            logger.error(f"Error storing file index: {e}")
    
    def get_file_index(self) -> List[Dict[str, Any]]:
        """Retrieve file index"""
        if self.files_file.exists():
            try:
                with open(self.files_file, 'r') as f:
                    data = json.load(f)
                    return data.get("files", [])
            except Exception as e:
                logger.error(f"Error loading file index: {e}")
        return []
    
    def search_files(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search files by name or path"""
        files = self.get_file_index()
        query_lower = query.lower()
        results = []
        
        for file_info in files:
            name = file_info.get("name", "").lower()
            path = file_info.get("path", "").lower()
            
            if query_lower in name or query_lower in path:
                results.append(file_info)
                if len(results) >= limit:
                    break
        
        return results
    
    def store_hardware_profile(self, profile: Dict[str, Any]):
        """Store hardware profile"""
        try:
            with open(self.hardware_file, 'w') as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "profile": profile
                }, f, indent=2)
            logger.info("Stored hardware profile")
        except Exception as e:
            logger.error(f"Error storing hardware profile: {e}")
    
    def get_hardware_profile(self) -> Dict[str, Any]:
        """Retrieve hardware profile"""
        if self.hardware_file.exists():
            try:
                with open(self.hardware_file, 'r') as f:
                    data = json.load(f)
                    return data.get("profile", {})
            except Exception as e:
                logger.error(f"Error loading hardware profile: {e}")
        return {}
    
    def store_user_pattern(self, pattern_type: str, data: Any):
        """Store user behavior patterns"""
        patterns = self.get_user_patterns()
        patterns[pattern_type] = {
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        try:
            with open(self.patterns_file, 'w') as f:
                json.dump(patterns, f, indent=2)
            logger.info(f"Stored user pattern: {pattern_type}")
        except Exception as e:
            logger.error(f"Error storing user pattern: {e}")
    
    def get_user_patterns(self) -> Dict[str, Any]:
        """Retrieve all user patterns"""
        if self.patterns_file.exists():
            try:
                with open(self.patterns_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading user patterns: {e}")
        return {}
    
    def get_system_summary(self) -> Dict[str, Any]:
        """Get a summary of all stored knowledge"""
        apps = self.get_applications()
        files = self.get_file_index()
        hardware = self.get_hardware_profile()
        patterns = self.get_user_patterns()
        
        return {
            "applications": {
                "count": len(apps),
                "top_5": [app.get("name") for app in apps[:5]]
            },
            "files": {
                "count": len(files),
                "total_size": sum(f.get("size", 0) for f in files)
            },
            "hardware": {
                "os": hardware.get("os", {}).get("system"),
                "cpu_cores": hardware.get("cpu", {}).get("logical_cores"),
                "memory_gb": round(hardware.get("memory", {}).get("total", 0) / (1024**3), 2)
            },
            "patterns": list(patterns.keys())
        }
    
    def export_knowledge(self, output_file: Path):
        """Export all knowledge to a single JSON file"""
        knowledge = {
            "timestamp": datetime.now().isoformat(),
            "applications": self.get_applications(),
            "files": self.get_file_index(),
            "hardware": self.get_hardware_profile(),
            "patterns": self.get_user_patterns()
        }
        
        try:
            with open(output_file, 'w') as f:
                json.dump(knowledge, f, indent=2)
            logger.info(f"Exported knowledge to {output_file}")
        except Exception as e:
            logger.error(f"Error exporting knowledge: {e}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    kb = KnowledgeBase()
    summary = kb.get_system_summary()
    print(f"Knowledge Base Summary: {json.dumps(summary, indent=2)}")
