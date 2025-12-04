"""State management for tracking sync timestamps."""
import json
import os
from datetime import datetime
from typing import Optional
import logging


logger = logging.getLogger("sync_automation")


class StateManager:
    """Manages sync state persistence."""
    
    def __init__(self, state_file: str = "sync_state.json"):
        """
        Initialize state manager.
        
        Args:
            state_file: Path to state file
        """
        self.state_file = state_file
        self._state = self._load_state()
    
    def _load_state(self) -> dict:
        """Load state from file."""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Could not load state file: {e}")
                return {}
        return {}
    
    def _save_state(self):
        """Save state to file."""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self._state, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save state file: {e}")
    
    def get_last_sync(self) -> Optional[datetime]:
        """
        Get last sync timestamp.
        
        Returns:
            Last sync datetime or None if never synced
        """
        last_sync_str = self._state.get('last_sync')
        if last_sync_str:
            try:
                return datetime.fromisoformat(last_sync_str)
            except ValueError:
                logger.warning(f"Invalid last_sync timestamp: {last_sync_str}")
                return None
        return None
    
    def update_last_sync(self, timestamp: Optional[datetime] = None):
        """
        Update last sync timestamp.
        
        Args:
            timestamp: Timestamp to set (defaults to now)
        """
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        self._state['last_sync'] = timestamp.isoformat()
        self._save_state()
        logger.info(f"Updated last sync timestamp to {timestamp.isoformat()}")
    
    def get_value(self, key: str) -> Optional[any]:
        """Get a value from state."""
        return self._state.get(key)
    
    def set_value(self, key: str, value: any):
        """Set a value in state."""
        self._state[key] = value
        self._save_state()
