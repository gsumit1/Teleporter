"""
PrepPro - Presentation & Preparation Professional
A native macOS application for invisible notes during screen sharing
"""

__version__ = "2.0.0"
__author__ = "PrepPro Team"

from .app import PrepProApp
from .controllers import MainWindowController, ContentListController
from .content_manager import ContentManager

__all__ = [
    'PrepProApp',
    'MainWindowController',
    'ContentListController',
    'ContentManager'
]
