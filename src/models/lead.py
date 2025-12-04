"""Lead data model."""
from enum import Enum
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class LeadStatus(str, Enum):
    """Lead status enumeration."""
    NEW = "NEW"
    CONTACTED = "CONTACTED"
    QUALIFIED = "QUALIFIED"
    LOST = "LOST"


class Lead(BaseModel):
    """Lead model representing an Airtable lead record."""
    
    id: str = Field(..., description="Airtable record ID")
    name: str = Field(..., description="Lead name")
    email: str = Field(..., description="Lead email address")
    status: LeadStatus = Field(..., description="Lead status")
    source: Optional[str] = Field(None, description="Lead source (optional)")
    trello_card_id: Optional[str] = Field(None, description="Associated Trello card ID")
    updated_at: Optional[datetime] = Field(None, description="Last updated timestamp")
    last_synced_at: Optional[datetime] = Field(None, description="Last sync timestamp")
    
    @field_validator('updated_at', 'last_synced_at', mode='before')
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
    
    class Config:
        """Pydantic config."""
        use_enum_values = True
