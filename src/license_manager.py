"""
License Manager - Gumroad Integration for PrepPro
Handles license validation and trial management
"""

import json
import urllib.request
import urllib.error
import hashlib
from Foundation import NSUserDefaults
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class LicenseManager:
    """Manage software licensing with Gumroad"""
    
    # TODO: Replace with your actual Gumroad product permalink after creating product
    PRODUCT_PERMALINK = "preppro"  # Get this from Gumroad dashboard
    GUMROAD_API = "https://api.gumroad.com/v2/licenses/verify"
    
    # Set to False to disable license checking (for development)
    LICENSE_ENABLED = False
    
    def __init__(self):
        self.defaults = NSUserDefaults.standardUserDefaults()
        self.app_id = "com.preppro.app"
    
    def validate_license_key(self, license_key):
        """
        Validate license key with Gumroad API
        Returns: (success: bool, message: str, license_data: dict)
        """
        if not license_key or len(license_key.strip()) < 8:
            return False, "Invalid license key format", None
        
        license_key = license_key.strip()
        
        try:
            # Prepare request
            data = urllib.parse.urlencode({
                'product_permalink': self.PRODUCT_PERMALINK,
                'license_key': license_key,
                'increment_uses_count': 'false'  # Don't count validation as usage
            }).encode('utf-8')
            
            req = urllib.request.Request(
                self.GUMROAD_API,
                data=data,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
            
            if result.get('success'):
                purchase = result.get('purchase', {})
                
                # Check if license is valid and not refunded
                if not purchase.get('refunded') and not purchase.get('chargebacked'):
                    # Store license info
                    self.defaults.setObject_forKey_(license_key, f"{self.app_id}.license_key")
                    self.defaults.setObject_forKey_(
                        purchase.get('email', ''), 
                        f"{self.app_id}.license_email"
                    )
                    self.defaults.setObject_forKey_(
                        purchase.get('sale_id', ''), 
                        f"{self.app_id}.purchase_id"
                    )
                    self.defaults.setObject_forKey_(
                        datetime.now().isoformat(),
                        f"{self.app_id}.activation_date"
                    )
                    self.defaults.synchronize()
                    
                    logger.info("License validated successfully")
                    return True, "License activated successfully! ✓", purchase
                
                elif purchase.get('refunded'):
                    return False, "This license has been refunded", None
                elif purchase.get('chargebacked'):
                    return False, "This license has been charged back", None
                else:
                    return False, "Invalid license", None
            else:
                message = result.get('message', 'License verification failed')
                return False, message, None
                
        except urllib.error.HTTPError as e:
            logger.error(f"HTTP Error: {e.code}")
            if e.code == 404:
                return False, "License key not found", None
            return False, "Network error - please try again", None
            
        except urllib.error.URLError as e:
            logger.error(f"URL Error: {e}")
            return False, "Cannot connect to license server", None
            
        except Exception as e:
            logger.error(f"Error validating license: {e}")
            return False, f"Validation error: {str(e)}", None
    
    def get_hardware_id(self):
        """Generate unique hardware identifier for device locking"""
        import subprocess
        try:
            result = subprocess.run(
                ['ioreg', '-rd1', '-c', 'IOPlatformExpertDevice'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            for line in result.stdout.split('\n'):
                if 'IOPlatformSerialNumber' in line:
                    serial = line.split('"')[3]
                    # Hash for privacy
                    return hashlib.sha256(serial.encode()).hexdigest()[:16]
        except Exception as e:
            logger.error(f"Error getting hardware ID: {e}")
        return "unknown-device"
    
    def is_licensed(self):
        """Check if app has valid license stored"""
        if not self.LICENSE_ENABLED:
            return True  # Bypass license check
        license_key = self.defaults.stringForKey_(f"{self.app_id}.license_key")
        return license_key is not None and len(license_key) > 0
    
    def get_stored_license(self):
        """Get stored license information"""
        return {
            'license_key': self.defaults.stringForKey_(f"{self.app_id}.license_key"),
            'email': self.defaults.stringForKey_(f"{self.app_id}.license_email"),
            'purchase_id': self.defaults.stringForKey_(f"{self.app_id}.purchase_id"),
            'activation_date': self.defaults.stringForKey_(f"{self.app_id}.activation_date"),
        }
    
    def clear_license(self):
        """Remove stored license (for testing or deactivation)"""
        self.defaults.removeObjectForKey_(f"{self.app_id}.license_key")
        self.defaults.removeObjectForKey_(f"{self.app_id}.license_email")
        self.defaults.removeObjectForKey_(f"{self.app_id}.purchase_id")
        self.defaults.removeObjectForKey_(f"{self.app_id}.activation_date")
        self.defaults.synchronize()
        logger.info("License cleared")
    
    def requires_activation(self):
        """Check if app requires license activation"""
        if not self.LICENSE_ENABLED:
            return False  # No activation required
        return not self.is_licensed()
    

    

