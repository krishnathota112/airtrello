"""Retry decorator with exponential backoff."""
import time
import logging
from functools import wraps
from typing import Callable, Any
import requests


logger = logging.getLogger("sync_automation")


def retry_on_failure(max_retries: int = 3, backoff_factor: float = 1.0):
    """
    Decorator to retry function on transient failures.
    
    Args:
        max_retries: Maximum number of retry attempts
        backoff_factor: Exponential backoff factor (seconds)
    
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except requests.exceptions.RequestException as e:
                    last_exception = e
                    
                    # Check if it's a retryable error
                    if hasattr(e, 'response') and e.response is not None:
                        status_code = e.response.status_code
                        
                        # Retry on rate limits and server errors
                        if status_code in [429, 500, 502, 503, 504]:
                            if attempt < max_retries:
                                wait_time = backoff_factor * (2 ** attempt)
                                logger.warning(
                                    f"Request failed with status {status_code}. "
                                    f"Retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})",
                                    extra={'status_code': status_code, 'operation': 'retry'}
                                )
                                time.sleep(wait_time)
                                continue
                        else:
                            # Don't retry on client errors (4xx except 429)
                            logger.error(
                                f"Request failed with status {status_code}. Not retrying.",
                                extra={'status_code': status_code, 'error': str(e)}
                            )
                            raise
                    else:
                        # Network error, retry
                        if attempt < max_retries:
                            wait_time = backoff_factor * (2 ** attempt)
                            logger.warning(
                                f"Network error: {str(e)}. Retrying in {wait_time}s "
                                f"(attempt {attempt + 1}/{max_retries})",
                                extra={'operation': 'retry', 'error': str(e)}
                            )
                            time.sleep(wait_time)
                            continue
                        else:
                            raise
                except Exception as e:
                    # Don't retry on non-request exceptions
                    logger.error(f"Unexpected error: {str(e)}", extra={'error': str(e)})
                    raise
            
            # Max retries exceeded
            logger.error(
                f"Max retries ({max_retries}) exceeded",
                extra={'operation': 'retry_failed', 'error': str(last_exception)}
            )
            raise last_exception
        
        return wrapper
    return decorator
