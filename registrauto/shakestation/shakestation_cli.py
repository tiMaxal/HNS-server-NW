"""
ShakeStation CLI Tool

Standalone CLI for managing ShakeStation marketplace operations.
"""

import argparse
import sys
import yaml
import os
from typing import Optional
import logging
from api_client import ShakeStationAPI
from auto_accept import AutoAcceptManager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('ShakeStation')


def load_config() -> dict:
    """Load config from ~/.registrauto/config.yaml"""
    config_path = os.path.expanduser('~/.registrauto/config.yaml')
    
    if not os.path.exists(config_path):
        logger.error(f"Config not found: {config_path}")
        logger.info("Run 'python ../core/deploy.py init' first")
        sys.exit(1)
    
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def get_api_client(config: dict) -> Optional[ShakeStationAPI]:
    """Create API client from config"""
    ss_config = config.get('shakestation', {})
    api_key = ss_config.get('api_key')
    session_token = ss_config.get('session_token')
    
    if not api_key and not session_token:
        logger.error("No ShakeStation credentials found in config")
        logger.info("\nAdd to ~/.registrauto/config.yaml:")
        logger.info("shakestation:")
        logger.info("  session_token: 'your_session_token_here'")
        logger.info("\nSee api_client.py for instructions on getting session token")
        return None
    
    return ShakeStationAPI(api_key=api_key, session_token=session_token)


def cmd_list_domains(args):
    """List user's domains"""
    config = load_config()
    api = get_api_client(config)
    if not api:
        sys.exit(1)
    
    domains = api.get_user_domains()
    
    if not domains:
        logger.error("Failed to fetch domains")
        sys.exit(1)
    
    logger.info(f"\n{'='*80}")
    logger.info(f"{'DOMAIN':<20} {'STATUS':<12} {'MARKETPLACE':<15} {'PRICE (HNS)'}")
    logger.info(f"{'='*80}")
    
    for domain in domains:
        name = domain.get('name', 'N/A')
        status = domain.get('status', 'N/A')
        listed = 'Listed' if domain.get('listed') else 'Not Listed'
        price = domain.get('price', 0)
        
        logger.info(f"{name:<20} {status:<12} {listed:<15} {price:.2f}")
    
    logger.info(f"{'='*80}")
    logger.info(f"Total: {len(domains)} domain(s)\n")


def cmd_list_offers(args):
    """List received offers"""
    config = load_config()
    api = get_api_client(config)
    if not api:
        sys.exit(1)
    
    offers_data = api.get_offers_received()
    
    if not offers_data:
        logger.error("Failed to fetch offers")
        sys.exit(1)
    
    offers = offers_data.get('offers', [])
    
    if not offers:
        logger.info("No pending offers")
        return
    
    logger.info(f"\n{'='*90}")
    logger.info(f"{'DOMAIN':<15} {'OFFER':<12} {'LIST PRICE':<12} {'%':<8} {'BUYER':<20} {'STATUS'}")
    logger.info(f"{'='*90}")
    
    for offer in offers:
        domain = offer.get('domain', 'N/A')
        offer_price = offer.get('price', 0)
        list_price = offer.get('listPrice', 0)
        percent = (offer_price / list_price * 100) if list_price > 0 else 0
        buyer = offer.get('buyer', 'Unknown')[:20]
        status = offer.get('status', 'Pending')
        
        logger.info(
            f"{domain:<15} {offer_price:>10.2f} HNS "
            f"{list_price:>10.2f} HNS {percent:>6.1f}% "
            f"{buyer:<20} {status}"
        )
    
    logger.info(f"{'='*90}")
    logger.info(f"Total: {len(offers)} offer(s)\n")


def cmd_auto_accept(args):
    """Run auto-accept (once or daemon mode)"""
    config = load_config()
    api = get_api_client(config)
    if not api:
        sys.exit(1)
    
    manager = AutoAcceptManager(api, config)
    
    if args.daemon:
        from auto_accept import run_auto_accept_daemon
        interval = args.interval or 60
        logger.info(f"Starting daemon mode (interval: {interval} minutes)")
        run_auto_accept_daemon(api, config, interval)
    else:
        stats = manager.process_offers(dry_run=args.dry_run)
        
        if args.dry_run:
            logger.info("\n[DRY RUN MODE - No offers were actually accepted/rejected]")


def cmd_list_domain(args):
    """List a domain for sale"""
    config = load_config()
    api = get_api_client(config)
    if not api:
        sys.exit(1)
    
    success = api.list_domain(
        domain=args.domain,
        price=args.price,
        currency=args.currency
    )
    
    if success:
        logger.info(f"✓ Listed {args.domain} for {args.price} {args.currency}")
    else:
        logger.error(f"✗ Failed to list {args.domain}")
        sys.exit(1)


def cmd_delist_domain(args):
    """Remove domain from marketplace"""
    config = load_config()
    api = get_api_client(config)
    if not api:
        sys.exit(1)
    
    success = api.delist_domain(args.domain)
    
    if success:
        logger.info(f"✓ Delisted {args.domain}")
    else:
        logger.error(f"✗ Failed to delist {args.domain}")
        sys.exit(1)


def cmd_accept_offer(args):
    """Manually accept an offer"""
    config = load_config()
    api = get_api_client(config)
    if not api:
        sys.exit(1)
    
    success = api.accept_offer(args.offer_id)
    
    if success:
        logger.info(f"✓ Accepted offer {args.offer_id}")
    else:
        logger.error(f"✗ Failed to accept offer {args.offer_id}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='ShakeStation Marketplace CLI',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # list-domains
    subparsers.add_parser('list-domains', help='List your domains')
    
    # list-offers
    subparsers.add_parser('list-offers', help='List received offers')
    
    # auto-accept
    auto_parser = subparsers.add_parser('auto-accept', help='Auto-accept offers')
    auto_parser.add_argument('--dry-run', action='store_true',
                           help='Show what would be done without executing')
    auto_parser.add_argument('--daemon', action='store_true',
                           help='Run as daemon (continuous mode)')
    auto_parser.add_argument('--interval', type=int,
                           help='Check interval in minutes (daemon mode)')
    
    # list-domain
    list_parser = subparsers.add_parser('list', help='List domain for sale')
    list_parser.add_argument('domain', help='Domain name')
    list_parser.add_argument('price', type=float, help='Listing price')
    list_parser.add_argument('--currency', default='HNS',
                           choices=['HNS', 'BTC'], help='Currency')
    
    # delist
    delist_parser = subparsers.add_parser('delist', help='Remove from marketplace')
    delist_parser.add_argument('domain', help='Domain name')
    
    # accept
    accept_parser = subparsers.add_parser('accept', help='Accept specific offer')
    accept_parser.add_argument('offer_id', help='Offer ID')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Route to command handlers
    commands = {
        'list-domains': cmd_list_domains,
        'list-offers': cmd_list_offers,
        'auto-accept': cmd_auto_accept,
        'list': cmd_list_domain,
        'delist': cmd_delist_domain,
        'accept': cmd_accept_offer
    }
    
    handler = commands.get(args.command)
    if handler:
        try:
            handler(args)
        except KeyboardInterrupt:
            logger.info("\nCancelled by user")
            sys.exit(130)
        except Exception as e:
            logger.error(f"Error: {e}")
            sys.exit(1)
    else:
        logger.error(f"Unknown command: {args.command}")
        sys.exit(1)


if __name__ == '__main__':
    main()
