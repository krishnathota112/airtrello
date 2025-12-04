"""Main CLI entry point for sync automation."""
import argparse
import sys
from src.sync.sync_engine import SyncEngine
from src.utils.logger import setup_logger
from src.config import get_settings


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Two-Way Sync Automation: Airtable ↔ Trello"
    )
    parser.add_argument(
        '--initial-sync',
        action='store_true',
        help='Run initial sync to create cards for all leads'
    )
    parser.add_argument(
        '--full-sync',
        action='store_true',
        help='Run full bidirectional sync (default)'
    )
    parser.add_argument(
        '--log-level',
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Set logging level'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    try:
        settings = get_settings()
        log_level = args.log_level or settings.log_level
    except Exception as e:
        print(f"Error loading configuration: {e}")
        print("Please ensure .env file exists with required variables.")
        sys.exit(1)
    
    logger = setup_logger(level=log_level)
    logger.info("=" * 60)
    logger.info("Two-Way Sync Automation: Airtable ↔ Trello")
    logger.info("=" * 60)
    
    try:
        # Initialize sync engine
        engine = SyncEngine()
        
        # Run appropriate sync
        if args.initial_sync:
            logger.info("Running initial sync...")
            results = engine.initial_sync()
            logger.info("\nInitial Sync Results:")
            logger.info(f"  Created: {results['created']}")
            logger.info(f"  Linked: {results['linked']}")
            logger.info(f"  Errors: {results['errors']}")
        else:
            logger.info("Running full bidirectional sync...")
            results = engine.run_full_sync(include_initial=False)
            
            logger.info("\nSync Results:")
            if 'leads_to_tasks' in results:
                logger.info("  Lead → Task:")
                logger.info(f"    Updated: {results['leads_to_tasks']['updated']}")
                logger.info(f"    Skipped: {results['leads_to_tasks']['skipped']}")
                logger.info(f"    Errors: {results['leads_to_tasks']['errors']}")
            
            if 'tasks_to_leads' in results:
                logger.info("  Task → Lead:")
                logger.info(f"    Updated: {results['tasks_to_leads']['updated']}")
                logger.info(f"    Skipped: {results['tasks_to_leads']['skipped']}")
                logger.info(f"    Errors: {results['tasks_to_leads']['errors']}")
        
        logger.info("\n" + "=" * 60)
        logger.info("Sync completed successfully!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"\nSync failed with error: {e}")
        logger.error("Check logs/sync.log for details")
        sys.exit(1)


if __name__ == "__main__":
    main()
