"""Airtable API client."""
import requests
from typing import List, Optional
from datetime import datetime
import logging
from src.models.lead import Lead, LeadStatus
from src.config import get_settings
from src.utils.retry import retry_on_failure


logger = logging.getLogger("sync_automation")


class AirtableClient:
    """Client for interacting with Airtable API."""
    
    def __init__(self):
        """Initialize Airtable client."""
        self.settings = get_settings()
        self.base_url = f"https://api.airtable.com/v0/{self.settings.airtable_base_id}/{self.settings.airtable_table_name}"
        self.headers = {
            "Authorization": f"Bearer {self.settings.airtable_api_key}",
            "Content-Type": "application/json"
        }
    
    @retry_on_failure(max_retries=3, backoff_factor=1.0)
    def _make_request(self, method: str, url: str, **kwargs) -> requests.Response:
        """
        Make HTTP request with retry logic.
        
        Args:
            method: HTTP method
            url: Request URL
            **kwargs: Additional request arguments
        
        Returns:
            Response object
        """
        response = requests.request(method, url, headers=self.headers, **kwargs)
        response.raise_for_status()
        return response
    
    def _record_to_lead(self, record: dict) -> Lead:
        """
        Convert Airtable record to Lead model.
        
        Args:
            record: Airtable record
        
        Returns:
            Lead instance
        """
        fields = record.get('fields', {})
        
        return Lead(
            id=record['id'],
            name=fields.get('name', ''),
            email=fields.get('email', ''),
            status=LeadStatus(fields.get('status', 'NEW')),
            source=fields.get('source'),
            trello_card_id=fields.get('trello_card_id'),
            updated_at=fields.get('updated_at'),
            last_synced_at=fields.get('last_synced_at')
        )
    
    def get_all_leads(self, exclude_lost: bool = True) -> List[Lead]:
        """
        Fetch all leads from Airtable.
        
        Args:
            exclude_lost: Whether to exclude LOST leads
        
        Returns:
            List of Lead instances
        """
        logger.info("Fetching all leads from Airtable", extra={'operation': 'get_all_leads'})
        
        leads = []
        offset = None
        
        while True:
            params = {}
            if offset:
                params['offset'] = offset
            
            # Add filter to exclude LOST leads
            if exclude_lost:
                params['filterByFormula'] = "{status} != 'LOST'"
            
            try:
                response = self._make_request('GET', self.base_url, params=params)
                data = response.json()
                
                # Convert records to Lead objects
                for record in data.get('records', []):
                    try:
                        lead = self._record_to_lead(record)
                        leads.append(lead)
                    except Exception as e:
                        logger.warning(
                            f"Failed to parse lead record {record.get('id')}: {e}",
                            extra={'operation': 'parse_lead', 'error': str(e)}
                        )
                        continue
                
                # Check for pagination
                offset = data.get('offset')
                if not offset:
                    break
                    
            except Exception as e:
                logger.error(f"Failed to fetch leads: {e}", extra={'operation': 'get_all_leads', 'error': str(e)})
                raise
        
        logger.info(f"Fetched {len(leads)} leads from Airtable", extra={'operation': 'get_all_leads'})
        return leads
    
    def get_lead(self, lead_id: str) -> Optional[Lead]:
        """
        Fetch a single lead by ID.
        
        Args:
            lead_id: Airtable record ID
        
        Returns:
            Lead instance or None if not found
        """
        logger.info(f"Fetching lead {lead_id}", extra={'operation': 'get_lead', 'lead_id': lead_id})
        
        try:
            response = self._make_request('GET', f"{self.base_url}/{lead_id}")
            record = response.json()
            return self._record_to_lead(record)
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"Lead {lead_id} not found", extra={'operation': 'get_lead', 'lead_id': lead_id})
                return None
            raise
    
    def update_lead(self, lead_id: str, data: dict) -> Lead:
        """
        Update a lead in Airtable.
        
        Args:
            lead_id: Airtable record ID
            data: Fields to update
        
        Returns:
            Updated Lead instance
        """
        logger.info(
            f"Updating lead {lead_id}",
            extra={'operation': 'update_lead', 'lead_id': lead_id}
        )
        
        payload = {
            "fields": data
        }
        
        try:
            response = self._make_request('PATCH', f"{self.base_url}/{lead_id}", json=payload)
            record = response.json()
            logger.info(f"Successfully updated lead {lead_id}", extra={'operation': 'update_lead', 'lead_id': lead_id})
            return self._record_to_lead(record)
        except Exception as e:
            logger.error(
                f"Failed to update lead {lead_id}: {e}",
                extra={'operation': 'update_lead', 'lead_id': lead_id, 'error': str(e)}
            )
            raise
    
    def get_updated_since(self, timestamp: datetime) -> List[Lead]:
        """
        Fetch leads updated since a specific timestamp.
        
        Args:
            timestamp: Datetime to filter by
        
        Returns:
            List of Lead instances
        """
        logger.info(
            f"Fetching leads updated since {timestamp.isoformat()}",
            extra={'operation': 'get_updated_since'}
        )
        
        leads = []
        offset = None
        
        # Format timestamp for Airtable formula
        timestamp_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
        filter_formula = f"IS_AFTER({{updated_at}}, '{timestamp_str}')"
        
        while True:
            params = {'filterByFormula': filter_formula}
            if offset:
                params['offset'] = offset
            
            try:
                response = self._make_request('GET', self.base_url, params=params)
                data = response.json()
                
                for record in data.get('records', []):
                    try:
                        lead = self._record_to_lead(record)
                        leads.append(lead)
                    except Exception as e:
                        logger.warning(
                            f"Failed to parse lead record {record.get('id')}: {e}",
                            extra={'operation': 'parse_lead', 'error': str(e)}
                        )
                        continue
                
                offset = data.get('offset')
                if not offset:
                    break
                    
            except Exception as e:
                logger.error(
                    f"Failed to fetch updated leads: {e}",
                    extra={'operation': 'get_updated_since', 'error': str(e)}
                )
                raise
        
        logger.info(
            f"Fetched {len(leads)} updated leads",
            extra={'operation': 'get_updated_since'}
        )
        return leads
