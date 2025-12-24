# Project Structure

```
Teleporter/
├── src/                          # Source code directory
│   ├── __init__.py              # Package initialization
│   ├── constants.py             # Configuration and constants
│   ├── window_controller.py     # Window management logic
│   └── app.py                   # Main application class
│
├── teleporter.py                # Main entry point
├── teleporter_native.py         # Legacy single-file version (backup)
├── demo_protection.py           # Demo showing protection features
│
├── requirements.txt             # Python dependencies
├── run_native.sh               # Quick launcher script
│
└── docs/                        # Documentation
    ├── README.md
    ├── QUICKSTART.md
    ├── INTERVIEW_CHECKLIST.md
    ├── SCREEN_PROTECTION_GUIDE.md
    ├── VISUAL_GUIDE.md
    └── IMPLEMENTATION_SUMMARY.md
```

## Module Overview

### `src/constants.py`
- Window dimensions and positions
- Color schemes (protected/normal modes)
- Font configurations
- UI text strings
- Keyboard shortcuts

**Why separate?** Easy to customize without touching core logic.

### `src/window_controller.py`
- `NotesWindowController` class
- Window creation and management
- Menu bar integration
- Keyboard event handling
- Screen capture protection logic
- Auto-save functionality

**Why separate?** Encapsulates all window-related behavior.

### `src/app.py`
- `TeleporterApp` class
- Application lifecycle management
- Startup message display
- Entry point function

**Why separate?** Clean separation of app initialization from window logic.

### `teleporter.py`
- Main entry point
- Imports and runs the application

**Why at root?** Convenient execution: `python3 teleporter.py`

## Running the Application

```bash
# Method 1: Direct execution
python3 teleporter.py

# Method 2: Make executable
chmod +x teleporter.py
./teleporter.py

# Method 3: Use launcher script
./run_native.sh

# Method 4: From anywhere
python3 /path/to/Teleporter/teleporter.py
```

## Development Workflow

### Adding New Features

1. **Constants**: Add to `src/constants.py`
2. **Window behavior**: Modify `src/window_controller.py`
3. **App behavior**: Modify `src/app.py`

### Customizing Colors

Edit `src/constants.py`:
```python
# Change protected mode to blue theme
PROTECTED_HEADER_COLOR = (0.0, 0.1, 0.3, 0.95)
PROTECTED_WINDOW_BG = (0.0, 0.05, 0.15, 0.96)
PROTECTED_TEXT_BG = (0.05, 0.1, 0.2, 0.98)
```

### Customizing Window Size

Edit `src/constants.py`:
```python
WINDOW_WIDTH = 400  # Default: 300
WINDOW_HEIGHT = 250  # Default: 180
```

### Adding Menu Items

Edit `src/window_controller.py`, method `create_menubar()`:
```python
new_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
    "New Feature", "newFeature:", ""
)
new_item.setTarget_(self)
menu.addItem_(new_item)
```

Then add the handler method:
```python
def newFeature_(self, sender):
    # Your feature logic here
    pass
```

## Benefits of This Structure

### ✅ **Maintainability**
- Each module has a single responsibility
- Easy to find and modify specific features
- Clear separation of concerns

### ✅ **Scalability**
- Easy to add new modules (e.g., `preferences.py`, `hotkeys.py`)
- Can expand without bloating single file
- Modular testing possible

### ✅ **Customization**
- Change colors/sizes in one file (`constants.py`)
- No need to search through code
- Reduces risk of breaking logic

### ✅ **Collaboration**
- Multiple developers can work on different modules
- Clear ownership of components
- Easier code reviews

### ✅ **Documentation**
- Each module is self-documenting
- Clear imports show dependencies
- Easier to onboard new developers

## Migration from Legacy

The old `teleporter_native.py` is kept as a backup. The new modular version provides the same functionality with better organization.

### Differences:
- **Old**: Single 300-line file
- **New**: 4 focused modules (~100 lines each)

### Compatibility:
- Same features
- Same user experience
- Same keyboard shortcuts
- Same screen protection

## Future Extensions

Easy to add:

1. **Preferences Module** (`src/preferences.py`)
   - User settings
   - Theme selection
   - Custom hotkeys

2. **Hotkeys Module** (`src/hotkeys.py`)
   - Global hotkey registration
   - Custom key combinations

3. **Themes Module** (`src/themes.py`)
   - Pre-defined color schemes
   - Dark/light modes
   - Custom themes

4. **Utils Module** (`src/utils.py`)
   - Helper functions
   - Common utilities

## Testing

```bash
# Test the modular version
python3 teleporter.py

# Test imports
python3 -c "from src.constants import *; print('Constants OK')"
python3 -c "from src.window_controller import NotesWindowController; print('Controller OK')"
python3 -c "from src.app import TeleporterApp; print('App OK')"
```

## Contributing

When adding features:

1. **Check constants first** - Can it be configured?
2. **Follow module boundaries** - UI in controller, app logic in app
3. **Document changes** - Update this file
4. **Test thoroughly** - Ensure protection still works

---

**The modular structure makes Teleporter easier to maintain, extend, and customize while keeping the same powerful screen-share protection!** 🎯
