"""
ShakeStation Auto-Accept Handler

Automatically accepts offers on domains based on percentage of list price.
More flexible than fixed threshold - adapts to each domain's value.
"""

import time
from typing import Dict, List, Optional
import logging
from .api_client import ShakeStationAPI

logger = logging.getLogger('registrAuto.shakestation.auto_accept')


class AutoAcceptManager:
    """Manages automatic acceptance of domain offers"""
    
    def __init__(self, api: ShakeStationAPI, config: Dict):
        """
        Initialize auto-accept manager
        
        Args:
            api: ShakeStationAPI instance
            config: Configuration dict with auto_accept settings
        """
        self.api = api
        self.config = config.get('shakestation', {}).get('auto_accept', {})
        self.enabled = self.config.get('enabled', False)
        self.threshold_percent = self.config.get('threshold_percent', 70)
        self.min_price_hns = self.config.get('min_price_hns', 0)  # Minimum price filter
        self.whitelist = self.config.get('whitelist', [])  # Specific domains to auto-accept
        self.blacklist = self.config.get('blacklist', [])  # Domains to never auto-accept
    
    def process_offers(self, dry_run: bool = False) -> Dict:
        """Process all pending offers
        
        Args:
            dry_run: If True, only show what would be done without executing
        
        Returns:
            Dict with statistics: processed, accepted, rejected, skipped
        """
        if not self.enabled and not dry_run:
            logger.warning("Auto-accept is disabled in config")
            return {'error': 'Auto-accept disabled'}
        
        stats = {
            'processed': 0,
            'accepted': 0,
            'rejected': 0,
            'skipped': 0,
            'offers': []
        }
        
        # Get all received offers
        offers_data = self.api.get_offers_received()
        
        if not offers_data:
            logger.error("Failed to fetch offers")
            return stats
        
        offers = offers_data.get('offers', [])
        total_count = offers_data.get('totalCount', 0)
        
        logger.info(f"Processing {len(offers)} offers (total: {total_count})")
        
        for offer in offers:
            stats['processed'] += 1
            domain = offer.get('domain')
            offer_id = offer.get('offerId')
            offer_price = float(offer.get('price', 0))
            list_price = float(offer.get('listPrice', 0))
            
            # Skip if missing data
            if not all([domain, offer_id, offer_price, list_price]):
                logger.warning(f"Incomplete offer data: {offer}")
                stats['skipped'] += 1
                continue
            
            # Calculate offer percentage
            percent = (offer_price / list_price * 100) if list_price > 0 else 0
            
            decision = self._evaluate_offer(domain, offer_price, list_price, percent)
            
            offer_info = {
                'domain': domain,
                'offer_id': offer_id,
                'offer_price': offer_price,
                'list_price': list_price,
                'percent': percent,
                'decision': decision['action'],
                'reason': decision['reason']
            }
            
            stats['offers'].append(offer_info)
            
            logger.info(
                f"{domain}: {offer_price:.2f} HNS "
                f"({percent:.1f}% of {list_price:.2f} HNS) "
                f"-> {decision['action'].upper()} ({decision['reason']})"
            )
            
            if dry_run:
                logger.info("  [DRY RUN - No action taken]")
                continue
            
            # Execute decision
            if decision['action'] == 'accept':
                if self.api.accept_offer(offer_id):
                    stats['accepted'] += 1
                    logger.info(f"  ✓ Accepted offer on {domain}")
                else:
                    logger.error(f"  ✗ Failed to accept offer on {domain}")
                    stats['skipped'] += 1
            
            elif decision['action'] == 'reject':
                if self.api.reject_offer(offer_id):
                    stats['rejected'] += 1
                    logger.info(f"  ✓ Rejected offer on {domain}")
                else:
                    logger.error(f"  ✗ Failed to reject offer on {domain}")
                    stats['skipped'] += 1
            
            else:  # skip
                stats['skipped'] += 1
            
            # Rate limiting
            time.sleep(0.5)
        
        # Summary
        logger.info(f"\n{'='*60}")
        logger.info(f"Auto-Accept Summary:")
        logger.info(f"  Processed: {stats['processed']}")
        logger.info(f"  Accepted:  {stats['accepted']}")
        logger.info(f"  Rejected:  {stats['rejected']}")
        logger.info(f"  Skipped:   {stats['skipped']}")
        logger.info(f"{'='*60}\n")
        
        return stats
    
    def _evaluate_offer(self, domain: str, offer_price: float, 
                       list_price: float, percent: float) -> Dict:
        """Evaluate whether to accept an offer
        
        Returns:
            Dict with 'action' (accept/reject/skip) and 'reason'
        """
        # Check blacklist
        if domain in self.blacklist:
            return {
                'action': 'skip',
                'reason': 'Domain is blacklisted'
            }
        
        # Check whitelist (auto-accept if in whitelist)
        if self.whitelist and domain in self.whitelist:
            return {
                'action': 'accept',
                'reason': 'Domain is whitelisted'
            }
        
        # Check minimum price
        if self.min_price_hns > 0 and offer_price < self.min_price_hns:
            return {
                'action': 'skip',
                'reason': f'Below minimum price ({self.min_price_hns} HNS)'
            }
        
        # Check percentage threshold
        if percent >= self.threshold_percent:
            return {
                'action': 'accept',
                'reason': f'{percent:.1f}% >= threshold ({self.threshold_percent}%)'
            }
        else:
            return {
                'action': 'skip',
                'reason': f'{percent:.1f}% < threshold ({self.threshold_percent}%)'
            }
    
    def set_threshold(self, percent: float) -> bool:
        """Update threshold percentage
        
        Args:
            percent: New threshold (0-100)
        
        Returns:
            True if valid and updated
        """
        if 0 <= percent <= 100:
            self.threshold_percent = percent
            logger.info(f"Updated threshold to {percent}%")
            return True
        else:
            logger.error(f"Invalid percentage: {percent}")
            return False
    
    def add_to_whitelist(self, domain: str):
        """Add domain to whitelist (always accept offers)"""
        if domain not in self.whitelist:
            self.whitelist.append(domain)
            logger.info(f"Added {domain} to whitelist")
    
    def add_to_blacklist(self, domain: str):
        """Add domain to blacklist (never auto-accept offers)"""
        if domain not in self.blacklist:
            self.blacklist.append(domain)
            logger.info(f"Added {domain} to blacklist")
    
    def remove_from_whitelist(self, domain: str):
        """Remove domain from whitelist"""
        if domain in self.whitelist:
            self.whitelist.remove(domain)
            logger.info(f"Removed {domain} from whitelist")
    
    def remove_from_blacklist(self, domain: str):
        """Remove domain from blacklist"""
        if domain in self.blacklist:
            self.blacklist.remove(domain)
            logger.info(f"Removed {domain} from blacklist")


def run_auto_accept_daemon(api: ShakeStationAPI, config: Dict, 
                           interval_minutes: int = 60):
    """
    Run auto-accept as a daemon process
    
    Args:
        api: ShakeStationAPI instance
        config: Configuration dict
        interval_minutes: How often to check for offers
    """
    manager = AutoAcceptManager(api, config)
    
    logger.info(f"Starting auto-accept daemon (checking every {interval_minutes} minutes)")
    logger.info(f"Threshold: {manager.threshold_percent}% of list price")
    
    try:
        while True:
            logger.info(f"\n--- Checking offers at {time.strftime('%Y-%m-%d %H:%M:%S')} ---")
            manager.process_offers()
            
            logger.info(f"Sleeping for {interval_minutes} minutes...")
            time.sleep(interval_minutes * 60)
    
    except KeyboardInterrupt:
        logger.info("\nDaemon stopped by user")
    except Exception as e:
        logger.error(f"Daemon error: {e}")
