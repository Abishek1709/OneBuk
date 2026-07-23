import json
import os
import tempfile
import threading

class StorageManager:
    """
    Manages thread-safe, atomic JSON read/writes with in-memory caching.
    Ensures that offline data isn't corrupted during power loss or concurrent access.
    """
    def __init__(self, filepath: str):
        self.filepath = filepath
        self._cache = None
        self._lock = threading.Lock()
        
    def load(self) -> dict:
        """Loads data into memory cache once, returning the cached copy thereafter."""
        with self._lock:
            if self._cache is not None:
                return self._cache
                
            if not os.path.exists(self.filepath):
                self._cache = {}
                return self._cache
                
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self._cache = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._cache = {}
                
            return self._cache

    def save(self, data: dict):
        """
        Safely flushes data to disk using an atomic write pattern.
        Prevents file corruption if the Pi loses power mid-write.
        """
        with self._lock:
            self._cache = data
            dir_name = os.path.dirname(self.filepath) or "."
            
            # Write to a temporary file first
            fd, temp_path = tempfile.mkstemp(dir=dir_name, text=True)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
                    json.dump(data, temp_file, indent=2)
                
                # Atomically replace the target file
                os.replace(temp_path, self.filepath)
            except Exception as e:
                # Cleanup temp file on failure
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                raise e
