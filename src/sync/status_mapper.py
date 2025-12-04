"""Status mapping between Airtable and Trello."""
from typing import Dict
from src.models.lead import LeadStatus
from src.models.task import TaskStatus
from src.config import get_settings
import logging


logger = logging.getLogger("sync_automation")


class StatusMapper:
    """Maps statuses between Lead and Task systems."""
    
    def __init__(self):
        """Initialize status mapper with configuration."""
        self.settings = get_settings()
        
        # Lead status to Trello list ID mapping
        self._lead_to_trello: Dict[LeadStatus, str] = {
            LeadStatus.NEW: self.settings.trello_list_todo,
            LeadStatus.CONTACTED: self.settings.trello_list_in_progress,
            LeadStatus.QUALIFIED: self.settings.trello_list_done,
            LeadStatus.LOST: self.settings.trello_list_lost,
        }
        
        # Trello list ID to Lead status mapping (reverse)
        self._trello_to_lead: Dict[str, LeadStatus] = {
            self.settings.trello_list_todo: LeadStatus.NEW,
            self.settings.trello_list_in_progress: LeadStatus.CONTACTED,
            self.settings.trello_list_done: LeadStatus.QUALIFIED,
            self.settings.trello_list_lost: LeadStatus.LOST,
        }
        
        # Trello list ID to Task status mapping
        self._trello_to_task: Dict[str, TaskStatus] = {
            self.settings.trello_list_todo: TaskStatus.TODO,
            self.settings.trello_list_in_progress: TaskStatus.IN_PROGRESS,
            self.settings.trello_list_done: TaskStatus.DONE,
        }
    
    def lead_status_to_trello_list(self, status: LeadStatus) -> str:
        """
        Map lead status to Trello list ID.
        
        Args:
            status: Lead status
        
        Returns:
            Trello list ID
        
        Raises:
            ValueError: If status is unknown
        """
        if status not in self._lead_to_trello:
            logger.error(f"Unknown lead status: {status}")
            raise ValueError(f"Unknown lead status: {status}")
        
        return self._lead_to_trello[status]
    
    def trello_list_to_lead_status(self, list_id: str) -> LeadStatus:
        """
        Map Trello list ID to lead status.
        
        Args:
            list_id: Trello list ID
        
        Returns:
            Lead status
        
        Raises:
            ValueError: If list_id is unknown
        """
        if list_id not in self._trello_to_lead:
            logger.error(f"Unknown Trello list ID: {list_id}")
            raise ValueError(f"Unknown Trello list ID: {list_id}")
        
        return self._trello_to_lead[list_id]
    
    def trello_list_to_task_status(self, list_id: str) -> TaskStatus:
        """
        Map Trello list ID to task status.
        
        Args:
            list_id: Trello list ID
        
        Returns:
            Task status
        
        Raises:
            ValueError: If list_id is unknown
        """
        if list_id not in self._trello_to_task:
            logger.error(f"Unknown Trello list ID for task status: {list_id}")
            raise ValueError(f"Unknown Trello list ID: {list_id}")
        
        return self._trello_to_task[list_id]
    
    def get_mapping_table(self) -> str:
        """
        Get human-readable mapping table.
        
        Returns:
            Formatted mapping table string
        """
        return """
Status Mapping:
--------------
Lead Status     | Trello List
NEW             | TODO
CONTACTED       | IN_PROGRESS
QUALIFIED       | DONE
LOST            | Archived/Lost
"""
