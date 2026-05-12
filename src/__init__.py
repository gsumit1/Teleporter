"""
CodePro - Coding Professional
A native macOS application for invisible notes during screen sharing
"""

__version__ = "2.0.0"
__author__ = "CodePro Team"

from .app import CodeProApp
from .controllers import MainWindowController, ContentListController
from .content_manager import ContentManager

__all__ = [
    'CodeProApp',
    'MainWindowController',
    'ContentListController',
    'ContentManager'
]
