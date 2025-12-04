"""Tests for idempotency in sync operations."""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.sync.sync_engine import SyncEngine
from src.models.lead import Lead, LeadStatus
from src.models.task import Task, TaskStatus


@pytest.fixture
def mock_clients():
    """Mock Airtable and Trello clients."""
    with patch('src.sync.sync_engine.AirtableClient') as mock_airtable, \
         patch('src.sync.sync_engine.TrelloClient') as mock_trello, \
         patch('src.sync.sync_engine.StatusMapper') as mock_mapper, \
         patch('src.sync.sync_engine.StateManager') as mock_state:
        
        yield {
            'airtable': mock_airtable.return_value,
            'trello': mock_trello.return_value,
            'mapper': mock_mapper.return_value,
            'state': mock_state.return_value
        }


def test_no_duplicate_cards_on_initial_sync(mock_clients):
    """Test that initial sync doesn't create duplicate cards."""
    engine = SyncEngine()
    
    # Mock lead with existing trello_card_id
    lead = Lead(
        id="lead123",
        name="John Doe",
        email="john@example.com",
        status=LeadStatus.NEW,
        trello_card_id="card123"
    )
    
    # Mock card exists
    card = Task(
        id="card123",
        title="John Doe — NEW",
        status=TaskStatus.TODO,
        lead_id="lead123"
    )
    
    mock_clients['airtable'].get_all_leads.return_value = [lead]
    mock_clients['trello'].get_card.return_value = card
    
    # Run initial sync
    results = engine.initial_sync()
    
    # Should not create new card
    assert results['created'] == 0
    assert results['linked'] == 1
    mock_clients['trello'].create_card.assert_not_called()


def test_no_duplicate_cards_when_card_exists(mock_clients):
    """Test that initial sync finds existing cards by lead_id."""
    engine = SyncEngine()
    
    # Mock lead without trello_card_id
    lead = Lead(
        id="lead123",
        name="John Doe",
        email="john@example.com",
        status=LeadStatus.NEW,
        trello_card_id=None
    )
    
    # Mock existing card with matching lead_id
    card = Task(
        id="card123",
        title="John Doe — NEW",
        status=TaskStatus.TODO,
        lead_id="lead123",
        notes="LeadID: lead123"
    )
    
    mock_clients['airtable'].get_all_leads.return_value = [lead]
    mock_clients['trello'].get_card.return_value = None  # No card by ID
    mock_clients['trello'].find_card_by_lead_id.return_value = card  # But found by search
    
    # Run initial sync
    results = engine.initial_sync()
    
    # Should link existing card, not create new one
    assert results['created'] == 0
    assert results['linked'] == 1
    mock_clients['trello'].create_card.assert_not_called()
    mock_clients['airtable'].update_lead.assert_called_once()


def test_no_update_when_unchanged(mock_clients):
    """Test that sync skips updates when nothing changed."""
    engine = SyncEngine()
    
    # Mock lead
    lead = Lead(
        id="lead123",
        name="John Doe",
        email="john@example.com",
        status=LeadStatus.NEW,
        trello_card_id="card123"
    )
    
    # Mock card with matching data
    card = Task(
        id="card123",
        title="John Doe — NEW",
        status=TaskStatus.TODO,
        lead_id="lead123",
        list_id="list_todo_123"
    )
    
    mock_clients['airtable'].get_all_leads.return_value = [lead]
    mock_clients['trello'].get_card.return_value = card
    mock_clients['mapper'].lead_status_to_trello_list.return_value = "list_todo_123"
    
    # Run sync
    results = engine.sync_leads_to_tasks(full_sync=True)
    
    # Should skip update (idempotency)
    assert results['skipped'] == 1
    assert results['updated'] == 0
    # update_card should not be called since nothing changed
    mock_clients['trello'].update_card.assert_not_called()


def test_update_only_when_changed(mock_clients):
    """Test that sync updates only when data actually changed."""
    engine = SyncEngine()
    
    # Mock lead with updated status
    lead = Lead(
        id="lead123",
        name="John Doe",
        email="john@example.com",
        status=LeadStatus.CONTACTED,  # Changed status
        trello_card_id="card123"
    )
    
    # Mock card with old status
    card = Task(
        id="card123",
        title="John Doe — NEW",  # Old title
        status=TaskStatus.TODO,
        lead_id="lead123",
        list_id="list_todo_123"
    )
    
    mock_clients['airtable'].get_all_leads.return_value = [lead]
    mock_clients['trello'].get_card.return_value = card
    mock_clients['mapper'].lead_status_to_trello_list.return_value = "list_progress_123"
    
    # Mock update_card to return updated card
    updated_card = Task(
        id="card123",
        title="John Doe — CONTACTED",
        status=TaskStatus.IN_PROGRESS,
        lead_id="lead123",
        list_id="list_progress_123"
    )
    mock_clients['trello'].update_card.return_value = updated_card
    
    # Run sync
    results = engine.sync_leads_to_tasks(full_sync=True)
    
    # Should update
    assert results['updated'] == 1
    assert results['skipped'] == 0
    mock_clients['trello'].update_card.assert_called_once()


def test_multiple_syncs_produce_same_result(mock_clients):
    """Test that running sync multiple times doesn't cause issues."""
    engine = SyncEngine()
    
    # Mock unchanged data
    lead = Lead(
        id="lead123",
        name="John Doe",
        email="john@example.com",
        status=LeadStatus.NEW,
        trello_card_id="card123"
    )
    
    card = Task(
        id="card123",
        title="John Doe — NEW",
        status=TaskStatus.TODO,
        lead_id="lead123",
        list_id="list_todo_123"
    )
    
    mock_clients['airtable'].get_all_leads.return_value = [lead]
    mock_clients['trello'].get_card.return_value = card
    mock_clients['mapper'].lead_status_to_trello_list.return_value = "list_todo_123"
    
    # Run sync multiple times
    results1 = engine.sync_leads_to_tasks(full_sync=True)
    results2 = engine.sync_leads_to_tasks(full_sync=True)
    results3 = engine.sync_leads_to_tasks(full_sync=True)
    
    # All should skip (idempotent)
    assert results1['skipped'] == 1 and results1['updated'] == 0
    assert results2['skipped'] == 1 and results2['updated'] == 0
    assert results3['skipped'] == 1 and results3['updated'] == 0
    
    # No updates should be made
    mock_clients['trello'].update_card.assert_not_called()
