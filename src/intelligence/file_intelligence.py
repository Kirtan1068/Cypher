"""
File Intelligence - Semantic File Search and Organization
Provides intelligent file operations using content understanding and metadata.
"""
import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger("file-intelligence")

class FileIntelligence:
    """Intelligent file operations with semantic search and organization"""
    
    def __init__(self, knowledge_base=None):
        self.knowledge_base = knowledge_base
    
    def semantic_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search files using natural language query"""
        if not self.knowledge_base:
            logger.warning("Knowledge base not available")
            return []
        
        # Get file index
        files = self.knowledge_base.get_file_index()
        
        # Simple keyword matching (can be enhanced with embeddings)
        query_lower = query.lower()
        results = []
        
        for file_info in files:
            score = 0
            name = file_info.get("name", "").lower()
            path = file_info.get("path", "").lower()
            ext = file_info.get("extension", "").lower()
            
            # Keyword matching
            if query_lower in name:
                score += 10
            if query_lower in path:
                score += 5
            
            # Extension matching
            if "python" in query_lower and ext == ".py":
                score += 8
            elif "document" in query_lower and ext in [".doc", ".docx", ".pdf"]:
                score += 8
            elif "image" in query_lower and ext in [".jpg", ".png", ".gif"]:
                score += 8
            elif "video" in query_lower and ext in [".mp4", ".avi", ".mkv"]:
                score += 8
            
            # Time-based queries
            if "recent" in query_lower or "last week" in query_lower:
                modified = datetime.fromisoformat(file_info.get("modified", "2000-01-01"))
                if datetime.now() - modified < timedelta(days=7):
                    score += 5
            
            if score > 0:
                file_info["score"] = score
                results.append(file_info)
        
        # Sort by score
        results.sort(key=lambda x: x.get("score", 0), reverse=True)
        return results[:limit]
    
    def organize_files(self, directory: str, strategy: str = "type") -> Dict[str, Any]:
        """Organize files in a directory"""
        dir_path = Path(directory)
        if not dir_path.exists():
            return {"success": False, "error": "Directory not found"}
        
        organized = {"moved": 0, "created_folders": []}
        
        if strategy == "type":
            # Organize by file type
            type_folders = {
                "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf"],
                "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg"],
                "Videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv"],
                "Audio": [".mp3", ".wav", ".flac", ".m4a", ".ogg"],
                "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
                "Code": [".py", ".js", ".java", ".cpp", ".c", ".html", ".css"]
            }
            
            for file in dir_path.iterdir():
                if file.is_file():
                    ext = file.suffix.lower()
                    
                    # Find matching category
                    for category, extensions in type_folders.items():
                        if ext in extensions:
                            category_dir = dir_path / category
                            category_dir.mkdir(exist_ok=True)
                            
                            if category not in organized["created_folders"]:
                                organized["created_folders"].append(category)
                            
                            # Move file
                            try:
                                file.rename(category_dir / file.name)
                                organized["moved"] += 1
                            except Exception as e:
                                logger.error(f"Error moving {file.name}: {e}")
                            break
        
        return {"success": True, **organized}
    
    def analyze_file(self, file_path: str) -> Dict[str, Any]:
        """Analyze file and extract metadata"""
        path = Path(file_path)
        if not path.exists():
            return {"error": "File not found"}
        
        stat = path.stat()
        analysis = {
            "name": path.name,
            "path": str(path.absolute()),
            "extension": path.suffix,
            "size": stat.st_size,
            "size_human": self._human_readable_size(stat.st_size),
            "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "is_text": path.suffix in [".txt", ".py", ".js", ".html", ".css", ".md"],
            "is_image": path.suffix in [".jpg", ".png", ".gif", ".bmp"],
            "is_document": path.suffix in [".pdf", ".doc", ".docx"]
        }
        
        # Try to read content for text files
        if analysis["is_text"] and stat.st_size < 1024 * 1024:  # < 1MB
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read(1000)  # First 1000 chars
                    analysis["preview"] = content
                    analysis["line_count"] = len(content.split('\n'))
            except:
                pass
        
        return analysis
    
    def _human_readable_size(self, size_bytes: int) -> str:
        """Convert bytes to human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    fi = FileIntelligence()
    
    # Test file analysis
    test_file = __file__
    analysis = fi.analyze_file(test_file)
    print(f"File Analysis: {analysis}")
