"""
setup.py - Build PrepPro.app for distribution
Usage: 
    python setup.py py2app
    python setup.py py2app -A  # Alias mode for testing
"""

from setuptools import setup

APP = ['teleporter.py']
DATA_FILES = [
    ('', ['README.md']),
]
OPTIONS = {
    'argv_emulation': False,
    'arch': 'universal2',  # Support both Intel and Apple Silicon
    'packages': ['AppKit', 'Foundation', 'objc', 'openpyxl', 'logging', 'sqlite3'],
    'semi_standalone': False,
    'strip': True,
    'includes': [
        'src',
        'src.app',
        'src.controllers',
        'src.controllers.content_list_controller',
        'src.controllers.main_window_controller',
        'src.controllers.settings_controller',
        'src.controllers.license_controller',
        'src.views',
        'src.views.resize_handle',
        'src.content_manager',
        'src.constants',
        'src.license_manager',
        'src.update_manager',
    ],
    'excludes': ['matplotlib', 'numpy', 'pandas', 'scipy', 'tkinter', 'PIL', 'Pillow'],
    'iconfile': 'app_icon.icns',  # Create this from iconset
    'plist': {
        'CFBundleName': 'PrepPro',
        'CFBundleDisplayName': 'PrepPro',
        'CFBundleIdentifier': 'com.qaworld.preppro',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'NSHumanReadableCopyright': '© 2026 PrepPro. All rights reserved.',
        'LSMinimumSystemVersion': '10.14.0',  # macOS Mojave and later
        'LSUIElement': True,  # Menu bar only app (no dock icon)
        'NSHighResolutionCapable': True,
        'NSRequiresAquaSystemAppearance': False,  # Support dark mode
    }
}

setup(
    app=APP,
    name='PrepPro',
    version='1.0.0',
    author='Your Name',
    author_email='your@email.com',
    url='https://yoursite.com',
    description='Screen-Share Invisible Notes - PrepPro helps you ace interviews and presentations',
    license='Proprietary',
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
