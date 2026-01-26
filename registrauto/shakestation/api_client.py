"""
ShakeStation API Client

Provides interface to ShakeStation.io marketplace API.
Based on reverse-engineered endpoints from the web interface.

Note: ShakeStation doesn't have public API docs yet. This module may need
updates as the API evolves. Contact ShakeStation support for official API access.
"""

import requests
import json
from typing import Dict, List, Optional
import logging

logger = logging.getLogger('registrAuto.shakestation')


class ShakeStationAPI:
    """ShakeStation.io API client"""
    
    BASE_URL = "https://shakestation.io/api"
    
    def __init__(self, api_key: Optional[str] = None, session_token: Optional[str] = None):
        """
        Initialize API client
        
        Args:
            api_key: API key (if available)
            session_token: Session token from logged-in browser
        
        Note: ShakeStation may use session-based auth. You can extract the
        session cookie from your browser after logging in.
        """
        self.api_key = api_key
        self.session_token = session_token
        self.session = requests.Session()
        
        if session_token:
            self.session.cookies.set('session', session_token)
    
    def _make_request(self, action: str, data: Optional[Dict] = None) -> Optional[Dict]:
        """Make API request
        
        Args:
            action: API action to perform
            data: Additional data to send
        
        Returns:
            API response as dict or None on error
        """
        payload = {
            'action': action,
            **(data or {})
        }
        
        try:
            response = self.session.post(
                self.BASE_URL,
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'User-Agent': 'registrAuto/0.1'
                }
            )
            
            response.raise_for_status()
            result = response.json()
            
            if not result.get('success', False):
                logger.error(f"API error: {result.get('message', 'Unknown error')}")
                return None
            
            return result
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            return None
        except json.JSONDecodeError:
            logger.error("Failed to parse API response")
            return None
    
    def get_user_domains(self) -> Optional[List[Dict]]:
        """Get list of domains owned by authenticated user
        
        Returns:
            List of domain dicts with name, status, marketplace info
        """
        result = self._make_request('getUserDomains')
        
        if result:
            return result.get('domains', [])
        return None
    
    def get_marketplace_listings(self, filters: Optional[Dict] = None) -> Optional[List[Dict]]:
        """Get marketplace listings
        
        Args:
            filters: Optional filters (price_min, price_max, etc.)
        
        Returns:
            List of marketplace listings
        """
        result = self._make_request('getMarketplace', filters)
        
        if result:
            return result.get('listings', [])
        return None
    
    def get_offers_received(self, page: int = 0) -> Optional[Dict]:
        """Get offers received on user's domains
        
        Args:
            page: Page number (pagination)
        
        Returns:
            Dict with 'offers' list and 'totalCount'
        """
        result = self._make_request('getOffersReceived', {
            'page': page,
            'sortKey': 'createdAt',
            'sortDirection': 'desc'
        })
        
        return result
    
    def get_domain_listing(self, domain: str) -> Optional[Dict]:
        """Get details for a specific marketplace listing
        
        Args:
            domain: Domain name (e.g., 'example')
        
        Returns:
            Listing details including price, offers
        """
        result = self._make_request('getDomainListing', {'domain': domain})
        
        if result:
            return result.get('listing')
        return None
    
    def accept_offer(self, offer_id: str) -> bool:
        """Accept an offer on a domain
        
        Args:
            offer_id: ID of the offer to accept
        
        Returns:
            True if successful
        """
        result = self._make_request('acceptOffer', {'offerId': offer_id})
        return result is not None
    
    def reject_offer(self, offer_id: str) -> bool:
        """Reject an offer on a domain
        
        Args:
            offer_id: ID of the offer to reject
        
        Returns:
            True if successful
        """
        result = self._make_request('rejectOffer', {'offerId': offer_id})
        return result is not None
    
    def list_domain(self, domain: str, price: float, currency: str = 'HNS') -> bool:
        """List a domain for sale on marketplace
        
        Args:
            domain: Domain name
            price: Listing price
            currency: Currency ('HNS' or 'BTC')
        
        Returns:
            True if successful
        """
        result = self._make_request('listDomain', {
            'domain': domain,
            'price': price,
            'currency': currency
        })
        return result is not None
    
    def delist_domain(self, domain: str) -> bool:
        """Remove domain from marketplace
        
        Args:
            domain: Domain name
        
        Returns:
            True if successful
        """
        result = self._make_request('delistDomain', {'domain': domain})
        return result is not None
    
    def update_listing_price(self, domain: str, new_price: float) -> bool:
        """Update the price of a listed domain
        
        Args:
            domain: Domain name
            new_price: New listing price in HNS
        
        Returns:
            True if successful
        """
        result = self._make_request('updateListing', {
            'domain': domain,
            'price': new_price
        })
        return result is not None


# Authentication helper
def authenticate_with_browser_session():
    """
    Instructions for getting session token:
    
    1. Log in to ShakeStation.io in your browser
    2. Open Developer Tools (F12)
    3. Go to Application/Storage -> Cookies
    4. Find 'session' cookie and copy its value
    5. Use that value when creating ShakeStationAPI instance
    
    Example:
        api = ShakeStationAPI(session_token='your_session_token_here')
    """
    print(__doc__)
    print("\nNote: This is a workaround until ShakeStation provides official API keys.")
    print("Contact ShakeStation support to request API access for automated trading.")


if __name__ == '__main__':
    # Test mode - show authentication instructions
    authenticate_with_browser_session()
