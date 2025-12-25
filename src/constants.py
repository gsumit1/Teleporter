"""
Constants and configuration for Teleporter
"""

# Window configuration
WINDOW_WIDTH = 300
WINDOW_HEIGHT = 180
WINDOW_INITIAL_X = 100
WINDOW_INITIAL_Y = 200

# Window size limits
WINDOW_MIN_WIDTH = 200
WINDOW_MIN_HEIGHT = 120
WINDOW_MAX_WIDTH = 800
WINDOW_MAX_HEIGHT = 600

# Size adjustment increments
SIZE_INCREMENT = 50

HEADER_HEIGHT = 20
TEXT_AREA_HEIGHT = WINDOW_HEIGHT - HEADER_HEIGHT

# Font configuration
HEADER_FONT_SIZE = 11
TEXT_FONT_NAME = "Monaco"
TEXT_FONT_SIZE = 11
SIZE_LABEL_FONT_SIZE = 9

# Colors - Protected mode (Light Sky Blue)
PROTECTED_HEADER_COLOR = (0.3, 0.6, 0.8, 0.95)
PROTECTED_WINDOW_BG = (0.5, 0.75, 0.9, 0.96)
PROTECTED_TEXT_BG = (0.55, 0.8, 0.95, 0.98)

# Colors - Normal mode (Gray)
NORMAL_HEADER_COLOR = (0.25, 0.25, 0.25, 0.95)
NORMAL_WINDOW_BG = (0.3, 0.3, 0.3, 0.96)
NORMAL_TEXT_BG = (0.35, 0.35, 0.35, 0.98)

# Text colors
TEXT_COLOR_LIGHT = (0.9, 0.9, 0.9, 1.0)
TEXT_COLOR_DIM = (0.6, 0.6, 0.6, 1.0)

# User defaults key
NOTES_STORAGE_KEY = "TeleporterNotes"

# UI Text
WINDOW_TITLE = "🛡️ Teleporter - Drag to Move"
SIZE_LABEL_TEXT = "↔ Resize"

# Menu bar icons
ICON_PROTECTED = "🛡️"
ICON_NORMAL = "◐"

# Keyboard shortcuts
KEY_CODE_ESCAPE = 53
MODIFIER_CONTROL = 262144
