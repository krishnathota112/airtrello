"""Task data model."""
from enum import Enum
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
import re


class TaskStatus(str, Enum):
    """Task status enumeration."""
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


class Task(BaseModel):
    """Task model representing a Trello card."""
    
    id: str = Field(..., description="Trello card ID")
    title: str = Field(..., description="Card title")
    status: TaskStatus = Field(..., description="Task status")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    notes: Optional[str] = Field(None, description="Card description/notes")
    updated_at: Optional[datetime] = Field(None, description="Last updated timestamp")
    list_id: Optional[str] = Field(None, description="Trello list ID")
    
    @field_validator('updated_at', mode='before')
    @classmethod
    def parse_datetime(cls, value):
        """Parse datetime from string if needed."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError:
                return datetime.fromisoformat(value)
        return value
    
    @field_validator('lead_id', mode='before')
    @classmethod
    def extract_lead_id(cls, value, info):
        """Extract lead_id from notes if not provided directly."""
        if value:
            return value
        
        # Try to extract from notes field
        notes = info.data.get('notes', '')
        if notes:
            match = re.search(r'LeadID:\s*([a-zA-Z0-9]+)', notes)
            if match:
                return match.group(1)
        
        return None
    
    class Config:
        """Pydantic config."""
        use_enum_values = True
