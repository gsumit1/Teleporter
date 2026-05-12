"""
Auto Update Manager for CodePro
Checks for updates from GitHub releases and prompts user to update
"""

import json
import urllib.request
import urllib.error
from Foundation import NSUserDefaults, NSObject
import objc
import logging
import subprocess
import os

logger = logging.getLogger(__name__)


class UpdateManager(NSObject):
    """Manage automatic updates for CodePro"""
    
    # TODO: Replace with your actual GitHub repository
    GITHUB_REPO = "yourusername/CodePro"  # Format: username/repo
    GITHUB_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    CURRENT_VERSION = "1.0.0"  # Update this with each release
    
    def init(self):
        self = objc.super(UpdateManager, self).init()
        if self is None:
            return None
        self.defaults = NSUserDefaults.standardUserDefaults()
        self.app_id = "com.codepro.app"
        return self
    
    def check_for_updates(self, show_no_update_alert=False):
        """
        Check for updates from GitHub releases
        Returns: (update_available: bool, latest_version: str, download_url: str, release_notes: str)
        """
        try:
            req = urllib.request.Request(
                self.GITHUB_API,
                headers={'Accept': 'application/vnd.github.v3+json'}
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                release_data = json.loads(response.read().decode('utf-8'))
            
            latest_version = release_data.get('tag_name', '').lstrip('v')
            release_notes = release_data.get('body', '')
            
            # Find DMG download URL
            download_url = None
            for asset in release_data.get('assets', []):
                if asset['name'].endswith('.dmg'):
                    download_url = asset['browser_download_url']
                    break
            
            if not download_url:
                logger.warning("No DMG file found in latest release")
                return False, None, None, None
            
            # Compare versions
            if self._is_newer_version(latest_version, self.CURRENT_VERSION):
                logger.info(f"Update available: {latest_version} (current: {self.CURRENT_VERSION})")
                return True, latest_version, download_url, release_notes
            else:
                logger.info(f"Already on latest version: {self.CURRENT_VERSION}")
                if show_no_update_alert:
                    self._show_no_update_alert()
                return False, None, None, None
                
        except urllib.error.HTTPError as e:
            logger.error(f"HTTP Error checking for updates: {e.code}")
            if show_no_update_alert:
                self._show_error_alert("Failed to check for updates. Please try again later.")
            return False, None, None, None
            
        except urllib.error.URLError as e:
            logger.error(f"URL Error checking for updates: {e}")
            if show_no_update_alert:
                self._show_error_alert("Cannot connect to update server. Check your internet connection.")
            return False, None, None, None
            
        except Exception as e:
            logger.error(f"Error checking for updates: {e}")
            return False, None, None, None
    
    def _is_newer_version(self, latest, current):
        """Compare version strings (e.g., '1.2.3' vs '1.2.0')"""
        try:
            latest_parts = [int(x) for x in latest.split('.')]
            current_parts = [int(x) for x in current.split('.')]
            
            # Pad shorter version with zeros
            max_len = max(len(latest_parts), len(current_parts))
            latest_parts += [0] * (max_len - len(latest_parts))
            current_parts += [0] * (max_len - len(current_parts))
            
            return latest_parts > current_parts
        except Exception as e:
            logger.error(f"Error comparing versions: {e}")
            return False
    
    def prompt_for_update(self, version, download_url, release_notes):
        """Show update dialog to user"""
        from AppKit import NSAlert, NSAlertFirstButtonReturn, NSInformationalAlertStyle
        
        alert = NSAlert.alloc().init()
        alert.setMessageText_(f"CodePro {version} is available!")
        
        # Format release notes
        notes_preview = release_notes[:300] + "..." if len(release_notes) > 300 else release_notes
        info_text = f"""A new version of CodePro is available.

Current version: {self.CURRENT_VERSION}
Latest version: {version}

What's new:
{notes_preview}

Would you like to download it now?"""
        
        alert.setInformativeText_(info_text)
        alert.setAlertStyle_(NSInformationalAlertStyle)
        alert.addButtonWithTitle_("Download Update")
        alert.addButtonWithTitle_("Later")
        alert.addButtonWithTitle_("Skip This Version")
        
        response = alert.runModal()
        
        if response == NSAlertFirstButtonReturn:  # Download Update
            self._open_download_page(download_url)
            return True
        elif response == NSAlertFirstButtonReturn + 2:  # Skip This Version
            self._skip_version(version)
            return False
        
        return False
    
    def _open_download_page(self, url):
        """Open download URL in browser"""
        subprocess.call(['open', url])
    
    def _skip_version(self, version):
        """Mark a version as skipped"""
        self.defaults.setObject_forKey_(version, f"{self.app_id}.skipped_version")
        self.defaults.synchronize()
    
    def should_skip_version(self, version):
        """Check if user has skipped this version"""
        skipped = self.defaults.stringForKey_(f"{self.app_id}.skipped_version")
        return skipped == version
    
    def _show_no_update_alert(self):
        """Show 'no update available' alert"""
        from AppKit import NSAlert, NSInformationalAlertStyle
        
        alert = NSAlert.alloc().init()
        alert.setMessageText_("You're up to date!")
        alert.setInformativeText_(f"CodePro {self.CURRENT_VERSION} is the latest version.")
        alert.setAlertStyle_(NSInformationalAlertStyle)
        alert.addButtonWithTitle_("OK")
        alert.runModal()
    
    def _show_error_alert(self, message):
        """Show error alert"""
        from AppKit import NSAlert, NSWarningAlertStyle
        
        alert = NSAlert.alloc().init()
        alert.setMessageText_("Update Check Failed")
        alert.setInformativeText_(message)
        alert.setAlertStyle_(NSWarningAlertStyle)
        alert.addButtonWithTitle_("OK")
        alert.runModal()
    
    def check_for_updates_silently(self):
        """
        Check for updates in background without showing alerts
        Only shows alert if update is available
        """
        update_available, version, download_url, release_notes = self.check_for_updates(show_no_update_alert=False)
        
        if update_available and not self.should_skip_version(version):
            self.prompt_for_update(version, download_url, release_notes)
    
    def get_last_check_time(self):
        """Get the last time we checked for updates"""
        return self.defaults.stringForKey_(f"{self.app_id}.last_update_check")
    
    def update_last_check_time(self):
        """Update the last check timestamp"""
        from datetime import datetime
        timestamp = datetime.now().isoformat()
        self.defaults.setObject_forKey_(timestamp, f"{self.app_id}.last_update_check")
        self.defaults.synchronize()
    
    def should_check_for_updates(self):
        """
        Determine if we should check for updates
        Checks once per day maximum
        """
        last_check = self.get_last_check_time()
        
        if not last_check:
            return True
        
        try:
            from datetime import datetime, timedelta
            last_check_date = datetime.fromisoformat(last_check)
            time_since_check = datetime.now() - last_check_date
            
            # Check once per day
            return time_since_check > timedelta(days=1)
        except Exception as e:
            logger.error(f"Error checking update time: {e}")
            return True
