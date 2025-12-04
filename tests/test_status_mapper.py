"""Tests for status mapper."""
import pytest
from src.sync.status_mapper import StatusMapper
from src.models.lead import LeadStatus
from src.models.task import TaskStatus
from unittest.mock import Mock, patch


@pytest.fixture
def mock_settings():
    """Mock settings for testing."""
    settings = Mock()
    settings.trello_list_todo = "list_todo_123"
    settings.trello_list_in_progress = "list_progress_123"
    settings.trello_list_done = "list_done_123"
    settings.trello_list_lost = "list_lost_123"
    return settings


@patch('src.sync.status_mapper.get_settings')
def test_lead_status_to_trello_list(mock_get_settings, mock_settings):
    """Test mapping lead status to Trello list."""
    mock_get_settings.return_value = mock_settings
    mapper = StatusMapper()
    
    # Test all valid mappings
    assert mapper.lead_status_to_trello_list(LeadStatus.NEW) == "list_todo_123"
    assert mapper.lead_status_to_trello_list(LeadStatus.CONTACTED) == "list_progress_123"
    assert mapper.lead_status_to_trello_list(LeadStatus.QUALIFIED) == "list_done_123"
    assert mapper.lead_status_to_trello_list(LeadStatus.LOST) == "list_lost_123"


@patch('src.sync.status_mapper.get_settings')
def test_trello_list_to_lead_status(mock_get_settings, mock_settings):
    """Test mapping Trello list to lead status."""
    mock_get_settings.return_value = mock_settings
    mapper = StatusMapper()
    
    # Test all valid reverse mappings
    assert mapper.trello_list_to_lead_status("list_todo_123") == LeadStatus.NEW
    assert mapper.trello_list_to_lead_status("list_progress_123") == LeadStatus.CONTACTED
    assert mapper.trello_list_to_lead_status("list_done_123") == LeadStatus.QUALIFIED
    assert mapper.trello_list_to_lead_status("list_lost_123") == LeadStatus.LOST


@patch('src.sync.status_mapper.get_settings')
def test_trello_list_to_task_status(mock_get_settings, mock_settings):
    """Test mapping Trello list to task status."""
    mock_get_settings.return_value = mock_settings
    mapper = StatusMapper()
    
    # Test valid mappings
    assert mapper.trello_list_to_task_status("list_todo_123") == TaskStatus.TODO
    assert mapper.trello_list_to_task_status("list_progress_123") == TaskStatus.IN_PROGRESS
    assert mapper.trello_list_to_task_status("list_done_123") == TaskStatus.DONE


@patch('src.sync.status_mapper.get_settings')
def test_invalid_list_id(mock_get_settings, mock_settings):
    """Test handling of invalid list ID."""
    mock_get_settings.return_value = mock_settings
    mapper = StatusMapper()
    
    # Should raise ValueError for unknown list ID
    with pytest.raises(ValueError):
        mapper.trello_list_to_lead_status("invalid_list_id")


@patch('src.sync.status_mapper.get_settings')
def test_bidirectional_mapping_consistency(mock_get_settings, mock_settings):
    """Test that bidirectional mapping is consistent."""
    mock_get_settings.return_value = mock_settings
    mapper = StatusMapper()
    
    # Test round-trip mapping
    for status in [LeadStatus.NEW, LeadStatus.CONTACTED, LeadStatus.QUALIFIED, LeadStatus.LOST]:
        list_id = mapper.lead_status_to_trello_list(status)
        reverse_status = mapper.trello_list_to_lead_status(list_id)
        assert reverse_status == status, f"Round-trip failed for {status}"
