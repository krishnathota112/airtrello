"""Trello API client."""
import requests
from typing import List, Optional
import logging
from src.models.task import Task, TaskStatus
from src.config import get_settings
from src.utils.retry import retry_on_failure


logger = logging.getLogger("sync_automation")


class TrelloClient:
    """Client for interacting with Trello API."""
    
    def __init__(self):
        """Initialize Trello client."""
        self.settings = get_settings()
        self.base_url = "https://api.trello.com/1"
        self.auth_params = {
            "key": self.settings.trello_api_key,
            "token": self.settings.trello_token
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
        # Merge auth params with any provided params
        params = kwargs.pop('params', {})
        params.update(self.auth_params)
        
        response = requests.request(method, url, params=params, **kwargs)
        response.raise_for_status()
        return response
    
    def _card_to_task(self, card: dict) -> Task:
        """
        Convert Trello card to Task model.
        
        Args:
            card: Trello card data
        
        Returns:
            Task instance
        """
        # Determine status from list ID
        list_id = card.get('idList')
        status = TaskStatus.TODO  # Default
        
        if list_id == self.settings.trello_list_in_progress:
            status = TaskStatus.IN_PROGRESS
        elif list_id == self.settings.trello_list_done:
            status = TaskStatus.DONE
        
        return Task(
            id=card['id'],
            title=card.get('name', ''),
            status=status,
            notes=card.get('desc', ''),
            updated_at=card.get('dateLastActivity'),
            list_id=list_id
        )
    
    def get_all_cards(self, board_id: Optional[str] = None) -> List[Task]:
        """
        Fetch all cards from a Trello board.
        
        Args:
            board_id: Board ID (defaults to configured board)
        
        Returns:
            List of Task instances
        """
        if board_id is None:
            board_id = self.settings.trello_board_id
        
        logger.info(f"Fetching all cards from board {board_id}", extra={'operation': 'get_all_cards'})
        
        url = f"{self.base_url}/boards/{board_id}/cards"
        
        try:
            response = self._make_request('GET', url)
            cards = response.json()
            
            tasks = []
            for card in cards:
                try:
                    task = self._card_to_task(card)
                    tasks.append(task)
                except Exception as e:
                    logger.warning(
                        f"Failed to parse card {card.get('id')}: {e}",
                        extra={'operation': 'parse_card', 'error': str(e)}
                    )
                    continue
            
            logger.info(f"Fetched {len(tasks)} cards", extra={'operation': 'get_all_cards'})
            return tasks
            
        except Exception as e:
            logger.error(f"Failed to fetch cards: {e}", extra={'operation': 'get_all_cards', 'error': str(e)})
            raise
    
    def create_card(self, list_id: str, title: str, description: str = "") -> Task:
        """
        Create a new Trello card.
        
        Args:
            list_id: Trello list ID
            title: Card title
            description: Card description
        
        Returns:
            Created Task instance
        """
        logger.info(f"Creating card: {title}", extra={'operation': 'create_card'})
        
        url = f"{self.base_url}/cards"
        params = {
            "idList": list_id,
            "name": title,
            "desc": description
        }
        
        try:
            response = self._make_request('POST', url, params=params)
            card = response.json()
            logger.info(f"Created card {card['id']}", extra={'operation': 'create_card', 'task_id': card['id']})
            return self._card_to_task(card)
        except Exception as e:
            logger.error(f"Failed to create card: {e}", extra={'operation': 'create_card', 'error': str(e)})
            raise
    
    def update_card(self, card_id: str, **kwargs) -> Task:
        """
        Update a Trello card.
        
        Args:
            card_id: Card ID
            **kwargs: Fields to update (name, desc, idList, etc.)
        
        Returns:
            Updated Task instance
        """
        logger.info(f"Updating card {card_id}", extra={'operation': 'update_card', 'task_id': card_id})
        
        url = f"{self.base_url}/cards/{card_id}"
        
        try:
            response = self._make_request('PUT', url, params=kwargs)
            card = response.json()
            logger.info(f"Updated card {card_id}", extra={'operation': 'update_card', 'task_id': card_id})
            return self._card_to_task(card)
        except Exception as e:
            logger.error(
                f"Failed to update card {card_id}: {e}",
                extra={'operation': 'update_card', 'task_id': card_id, 'error': str(e)}
            )
            raise
    
    def move_card(self, card_id: str, list_id: str) -> Task:
        """
        Move a card to a different list.
        
        Args:
            card_id: Card ID
            list_id: Target list ID
        
        Returns:
            Updated Task instance
        """
        logger.info(
            f"Moving card {card_id} to list {list_id}",
            extra={'operation': 'move_card', 'task_id': card_id}
        )
        
        return self.update_card(card_id, idList=list_id)
    
    def get_card(self, card_id: str) -> Optional[Task]:
        """
        Fetch a single card by ID.
        
        Args:
            card_id: Card ID
        
        Returns:
            Task instance or None if not found
        """
        logger.info(f"Fetching card {card_id}", extra={'operation': 'get_card', 'task_id': card_id})
        
        url = f"{self.base_url}/cards/{card_id}"
        
        try:
            response = self._make_request('GET', url)
            card = response.json()
            return self._card_to_task(card)
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"Card {card_id} not found", extra={'operation': 'get_card', 'task_id': card_id})
                return None
            raise
    
    def find_card_by_lead_id(self, lead_id: str, board_id: Optional[str] = None) -> Optional[Task]:
        """
        Search for a card containing a specific lead ID in its description.
        
        Args:
            lead_id: Lead ID to search for
            board_id: Board ID (defaults to configured board)
        
        Returns:
            Task instance or None if not found
        """
        logger.info(
            f"Searching for card with lead_id {lead_id}",
            extra={'operation': 'find_card_by_lead_id', 'lead_id': lead_id}
        )
        
        # Get all cards and search for matching lead_id
        all_cards = self.get_all_cards(board_id)
        
        for card in all_cards:
            if card.lead_id == lead_id:
                logger.info(
                    f"Found card {card.id} for lead {lead_id}",
                    extra={'operation': 'find_card_by_lead_id', 'lead_id': lead_id, 'task_id': card.id}
                )
                return card
        
        logger.info(
            f"No card found for lead {lead_id}",
            extra={'operation': 'find_card_by_lead_id', 'lead_id': lead_id}
        )
        return None
