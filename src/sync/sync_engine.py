"""Main synchronization engine."""
from typing import List, Optional
from datetime import datetime
import logging
from src.clients.airtable_client import AirtableClient
from src.clients.trello_client import TrelloClient
from src.sync.status_mapper import StatusMapper
from src.utils.state import StateManager
from src.models.lead import Lead
from src.models.task import Task


logger = logging.getLogger("sync_automation")


class SyncEngine:
    """Main synchronization engine for Airtable <-> Trello sync."""
    
    def __init__(self):
        """Initialize sync engine."""
        self.airtable = AirtableClient()
        self.trello = TrelloClient()
        self.mapper = StatusMapper()
        self.state = StateManager()
        
        logger.info("Sync engine initialized")
    
    def initial_sync(self):
        """
        Perform initial sync to ensure all leads have corresponding Trello cards.
        
        This method:
        1. Fetches all leads from Airtable (except LOST)
        2. For each lead, ensures a Trello card exists
        3. Links the card to the lead via trello_card_id
        """
        logger.info("Starting initial sync", extra={'operation': 'initial_sync'})
        
        # Fetch all leads
        leads = self.airtable.get_all_leads(exclude_lost=True)
        logger.info(f"Processing {len(leads)} leads for initial sync")
        
        created_count = 0
        linked_count = 0
        error_count = 0
        
        for lead in leads:
            try:
                card = None
                
                # Check if lead already has a trello_card_id
                if lead.trello_card_id:
                    # Verify the card exists
                    card = self.trello.get_card(lead.trello_card_id)
                    if card:
                        logger.info(
                            f"Lead {lead.id} already linked to card {card.id}",
                            extra={'operation': 'initial_sync', 'lead_id': lead.id, 'task_id': card.id}
                        )
                        linked_count += 1
                    else:
                        logger.warning(
                            f"Lead {lead.id} has invalid trello_card_id {lead.trello_card_id}",
                            extra={'operation': 'initial_sync', 'lead_id': lead.id}
                        )
                        lead.trello_card_id = None
                
                # If no valid card found, search for existing card
                if not card:
                    card = self.trello.find_card_by_lead_id(lead.id)
                    
                    if card:
                        logger.info(
                            f"Found existing card {card.id} for lead {lead.id}",
                            extra={'operation': 'initial_sync', 'lead_id': lead.id, 'task_id': card.id}
                        )
                        # Update Airtable with the card ID
                        self.airtable.update_lead(lead.id, {'trello_card_id': card.id})
                        linked_count += 1
                
                # If still no card, create a new one
                if not card:
                    list_id = self.mapper.lead_status_to_trello_list(lead.status)
                    title = f"{lead.name} — {lead.status}"
                    description = f"LeadID: {lead.id}\nEmail: {lead.email}"
                    if lead.source:
                        description += f"\nSource: {lead.source}"
                    
                    card = self.trello.create_card(list_id, title, description)
                    logger.info(
                        f"Created new card {card.id} for lead {lead.id}",
                        extra={'operation': 'initial_sync', 'lead_id': lead.id, 'task_id': card.id}
                    )
                    
                    # Update Airtable with the card ID
                    self.airtable.update_lead(lead.id, {
                        'trello_card_id': card.id,
                        'last_synced_at': datetime.utcnow().isoformat()
                    })
                    created_count += 1
                    
            except Exception as e:
                logger.error(
                    f"Failed to sync lead {lead.id}: {e}",
                    extra={'operation': 'initial_sync', 'lead_id': lead.id, 'error': str(e)}
                )
                error_count += 1
                continue
        
        logger.info(
            f"Initial sync complete: {created_count} created, {linked_count} linked, {error_count} errors",
            extra={'operation': 'initial_sync'}
        )
        
        return {
            'created': created_count,
            'linked': linked_count,
            'errors': error_count
        }
    
    def sync_leads_to_tasks(self, full_sync: bool = False):
        """
        Sync lead updates to Trello tasks.
        
        Args:
            full_sync: If True, sync all leads; if False, only sync updated leads
        
        This method:
        1. Fetches leads updated since last sync (or all leads if full_sync)
        2. Updates corresponding Trello cards
        3. Moves cards to appropriate lists based on status
        """
        logger.info("Starting Lead → Task sync", extra={'operation': 'sync_leads_to_tasks'})
        
        # Get leads to sync
        if full_sync:
            leads = self.airtable.get_all_leads(exclude_lost=True)
        else:
            last_sync = self.state.get_last_sync()
            if last_sync:
                leads = self.airtable.get_updated_since(last_sync)
            else:
                logger.warning("No last sync timestamp found, performing full sync")
                leads = self.airtable.get_all_leads(exclude_lost=True)
        
        logger.info(f"Syncing {len(leads)} leads to tasks")
        
        updated_count = 0
        skipped_count = 0
        error_count = 0
        
        for lead in leads:
            try:
                # Skip if no trello_card_id
                if not lead.trello_card_id:
                    logger.warning(
                        f"Lead {lead.id} has no trello_card_id, skipping",
                        extra={'operation': 'sync_leads_to_tasks', 'lead_id': lead.id}
                    )
                    skipped_count += 1
                    continue
                
                # Get the card
                card = self.trello.get_card(lead.trello_card_id)
                if not card:
                    logger.warning(
                        f"Card {lead.trello_card_id} not found for lead {lead.id}",
                        extra={'operation': 'sync_leads_to_tasks', 'lead_id': lead.id}
                    )
                    skipped_count += 1
                    continue
                
                # Determine if update is needed
                new_title = f"{lead.name} — {lead.status}"
                new_list_id = self.mapper.lead_status_to_trello_list(lead.status)
                
                needs_update = False
                update_params = {}
                
                if card.title != new_title:
                    update_params['name'] = new_title
                    needs_update = True
                
                if card.list_id != new_list_id:
                    update_params['idList'] = new_list_id
                    needs_update = True
                
                # Update if needed (idempotency)
                if needs_update:
                    self.trello.update_card(lead.trello_card_id, **update_params)
                    logger.info(
                        f"Updated card {lead.trello_card_id} for lead {lead.id}",
                        extra={'operation': 'sync_leads_to_tasks', 'lead_id': lead.id, 'task_id': lead.trello_card_id}
                    )
                    
                    # Update last_synced_at in Airtable
                    self.airtable.update_lead(lead.id, {
                        'last_synced_at': datetime.utcnow().isoformat()
                    })
                    updated_count += 1
                else:
                    logger.debug(
                        f"No updates needed for lead {lead.id}",
                        extra={'operation': 'sync_leads_to_tasks', 'lead_id': lead.id}
                    )
                    skipped_count += 1
                    
            except Exception as e:
                logger.error(
                    f"Failed to sync lead {lead.id} to task: {e}",
                    extra={'operation': 'sync_leads_to_tasks', 'lead_id': lead.id, 'error': str(e)}
                )
                error_count += 1
                continue
        
        logger.info(
            f"Lead → Task sync complete: {updated_count} updated, {skipped_count} skipped, {error_count} errors",
            extra={'operation': 'sync_leads_to_tasks'}
        )
        
        return {
            'updated': updated_count,
            'skipped': skipped_count,
            'errors': error_count
        }
    
    def sync_tasks_to_leads(self):
        """
        Sync task updates back to leads.
        
        This method:
        1. Fetches all Trello cards with LeadID references
        2. Compares card status with lead status
        3. Updates lead status if card is newer
        """
        logger.info("Starting Task → Lead sync", extra={'operation': 'sync_tasks_to_leads'})
        
        # Get all cards
        cards = self.trello.get_all_cards()
        logger.info(f"Processing {len(cards)} cards for Task → Lead sync")
        
        updated_count = 0
        skipped_count = 0
        error_count = 0
        
        for card in cards:
            try:
                # Skip if no lead_id
                if not card.lead_id:
                    skipped_count += 1
                    continue
                
                # Get the lead
                lead = self.airtable.get_lead(card.lead_id)
                if not lead:
                    logger.warning(
                        f"Lead {card.lead_id} not found for card {card.id}",
                        extra={'operation': 'sync_tasks_to_leads', 'task_id': card.id, 'lead_id': card.lead_id}
                    )
                    skipped_count += 1
                    continue
                
                # Determine new status from card's list
                new_status = self.mapper.trello_list_to_lead_status(card.list_id)
                
                # Update if status changed (idempotency)
                if lead.status != new_status:
                    # Check timestamps to avoid overwriting newer lead updates
                    if card.updated_at and lead.updated_at:
                        if card.updated_at < lead.updated_at:
                            logger.info(
                                f"Lead {lead.id} is newer than card {card.id}, skipping",
                                extra={'operation': 'sync_tasks_to_leads', 'lead_id': lead.id, 'task_id': card.id}
                            )
                            skipped_count += 1
                            continue
                    
                    self.airtable.update_lead(lead.id, {
                        'status': new_status.value,
                        'last_synced_at': datetime.utcnow().isoformat()
                    })
                    logger.info(
                        f"Updated lead {lead.id} status to {new_status} from card {card.id}",
                        extra={'operation': 'sync_tasks_to_leads', 'lead_id': lead.id, 'task_id': card.id}
                    )
                    updated_count += 1
                else:
                    skipped_count += 1
                    
            except Exception as e:
                logger.error(
                    f"Failed to sync task {card.id} to lead: {e}",
                    extra={'operation': 'sync_tasks_to_leads', 'task_id': card.id, 'error': str(e)}
                )
                error_count += 1
                continue
        
        logger.info(
            f"Task → Lead sync complete: {updated_count} updated, {skipped_count} skipped, {error_count} errors",
            extra={'operation': 'sync_tasks_to_leads'}
        )
        
        return {
            'updated': updated_count,
            'skipped': skipped_count,
            'errors': error_count
        }
    
    def run_full_sync(self, include_initial: bool = False):
        """
        Run complete bidirectional sync.
        
        Args:
            include_initial: Whether to run initial sync first
        
        Returns:
            Dictionary with sync results
        """
        logger.info("Starting full sync", extra={'operation': 'run_full_sync'})
        
        results = {}
        
        try:
            if include_initial:
                results['initial_sync'] = self.initial_sync()
            
            results['leads_to_tasks'] = self.sync_leads_to_tasks()
            results['tasks_to_leads'] = self.sync_tasks_to_leads()
            
            # Update last sync timestamp
            self.state.update_last_sync()
            
            logger.info("Full sync completed successfully", extra={'operation': 'run_full_sync'})
            
        except Exception as e:
            logger.error(f"Full sync failed: {e}", extra={'operation': 'run_full_sync', 'error': str(e)})
            raise
        
        return results
