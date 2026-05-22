"""Reusable browser environment module for Zhanghaodanao.

The API router, frontend page, and Electron IPC layer are thin adapters around
this package so the account-browser capability can be copied into another app.
"""

from .platforms import ALLOWED_PURPOSES, PLATFORMS
from .service import BrowserEnvError, BrowserEnvNotFoundError

__all__ = [
    "ALLOWED_PURPOSES",
    "PLATFORMS",
    "BrowserEnvError",
    "BrowserEnvNotFoundError",
]
