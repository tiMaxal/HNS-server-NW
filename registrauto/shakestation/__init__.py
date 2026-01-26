"""
ShakeStation Integration Package
"""

from .api_client import ShakeStationAPI
from .auto_accept import AutoAcceptManager

__all__ = ['ShakeStationAPI', 'AutoAcceptManager']
