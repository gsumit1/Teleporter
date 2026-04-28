"""
LLM Settings Controller
Manages LLM provider configuration for Interview Assistant
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSButton, NSPopUpButton, NSSecureTextField,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSMiniaturizableWindowMask, NSBackingStoreBuffered, NSFloatingWindowLevel,
    NSBezelStyleRounded, NSColor, NSTextFieldSquareBezel
)
from Foundation import NSObject, NSUserDefaults
import objc

from ..services.llm_service import LLMService

logger = logging.getLogger(__name__)


class LLMSettingsController(NSObject):
    """Controller for LLM settings window"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(LLMSettingsController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.window = None
        self.llm_service = LLMService()
        
        return self
    
    def showLLMSettings_(self, sender):
        """Show the LLM settings window"""
        logger.info("Opening LLM Settings window")
        try:
            if self.window is not None:
                try:
                    self.window.close()
                except:
                    pass
                self.window = None
            
            # Create window
            frame = NSMakeRect(250, 350, 500, 400)
            style_mask = NSTitledWindowMask | NSClosableWindowMask | NSMiniaturizableWindowMask
            
            self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                frame,
                style_mask,
                NSBackingStoreBuffered,
                False
            )
            
            self.window.setTitle_("LLM Configuration")
            self.window.setLevel_(NSFloatingWindowLevel)
            self.window.setReleasedWhenClosed_(False)
            
            self.content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 500, 400))
            
            # Title
            self.title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 350, 460, 30))
            self.title_label.setStringValue_("🤖 LLM Configuration")
            self.title_label.setBezeled_(False)
            self.title_label.setDrawsBackground_(False)
            self.title_label.setEditable_(False)
            self.title_label.setFont_(NSFont.boldSystemFontOfSize_(18))
            
            # Description
            self.desc_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 310, 460, 35))
            self.desc_label.setStringValue_("Configure the AI model used by the Interview Assistant to generate answers.")
            self.desc_label.setBezeled_(False)
            self.desc_label.setDrawsBackground_(False)
            self.desc_label.setEditable_(False)
            self.desc_label.setTextColor_(NSColor.secondaryLabelColor())
            
            # Provider selection
            y_pos = 260
            self.provider_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 120, 20))
            self.provider_label.setStringValue_("LLM Provider:")
            self.provider_label.setBezeled_(False)
            self.provider_label.setDrawsBackground_(False)
            self.provider_label.setEditable_(False)
            
            self.provider_popup = NSPopUpButton.alloc().initWithFrame_(NSMakeRect(150, y_pos - 3, 200, 26))
            self.provider_popup.removeAllItems()
            
            # Add providers
            for provider_id, provider_info in LLMService.PROVIDERS.items():
                self.provider_popup.addItemWithTitle_(provider_info['name'])
                self.provider_popup.lastItem().setRepresentedObject_(provider_id)
            
            # Set current provider
            current_provider = self.llm_service.get_provider()
            for i, (pid, pinfo) in enumerate(LLMService.PROVIDERS.items()):
                if pid == current_provider:
                    self.provider_popup.selectItemAtIndex_(i)
                    break
            
            self.provider_popup.setTarget_(self)
            self.provider_popup.setAction_("providerChanged:")
            
            # Model selection
            y_pos -= 40
            self.model_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 120, 20))
            self.model_label.setStringValue_("Model:")
            self.model_label.setBezeled_(False)
            self.model_label.setDrawsBackground_(False)
            self.model_label.setEditable_(False)
            
            self.model_popup = NSPopUpButton.alloc().initWithFrame_(NSMakeRect(150, y_pos - 3, 300, 26))
            self._update_model_list()
            
            # API Key
            y_pos -= 50
            self.api_key_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 120, 20))
            self.api_key_label.setStringValue_("API Key:")
            self.api_key_label.setBezeled_(False)
            self.api_key_label.setDrawsBackground_(False)
            self.api_key_label.setEditable_(False)
            
            self.api_key_field = NSSecureTextField.alloc().initWithFrame_(NSMakeRect(150, y_pos - 2, 300, 24))
            self.api_key_field.setPlaceholderString_("Enter your API key...")
            current_key = self.llm_service.get_api_key()
            if current_key:
                self.api_key_field.setStringValue_(current_key)
            
            # Show/Hide API key toggle
            self.show_key_button = NSButton.alloc().initWithFrame_(NSMakeRect(455, y_pos - 5, 30, 30))
            self.show_key_button.setTitle_("👁")
            self.show_key_button.setBezelStyle_(NSBezelStyleRounded)
            self.show_key_button.setTarget_(self)
            self.show_key_button.setAction_("toggleShowKey:")
            self.is_key_visible = False
            
            # Help text
            y_pos -= 30
            self.help_label = NSTextField.alloc().initWithFrame_(NSMakeRect(150, y_pos, 300, 20))
            self.help_label.setStringValue_("Get API key from provider's dashboard")
            self.help_label.setBezeled_(False)
            self.help_label.setDrawsBackground_(False)
            self.help_label.setEditable_(False)
            self.help_label.setTextColor_(NSColor.secondaryLabelColor())
            self.help_label.setFont_(NSFont.systemFontOfSize_(11))
            
            # Provider-specific links
            y_pos -= 30
            self.link_button = NSButton.alloc().initWithFrame_(NSMakeRect(150, y_pos, 200, 24))
            self.link_button.setTitle_("Get API Key →")
            self.link_button.setBezelStyle_(NSBezelStyleRounded)
            self.link_button.setTarget_(self)
            self.link_button.setAction_("openProviderLink:")
            
            # Status indicator
            y_pos -= 50
            self.status_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 460, 25))
            self._update_status()
            self.status_label.setBezeled_(False)
            self.status_label.setDrawsBackground_(False)
            self.status_label.setEditable_(False)
            self.status_label.setFont_(NSFont.boldSystemFontOfSize_(12))
            
            # Test button
            y_pos -= 35
            self.test_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, y_pos, 120, 32))
            self.test_button.setTitle_("Test Connection")
            self.test_button.setBezelStyle_(NSBezelStyleRounded)
            self.test_button.setTarget_(self)
            self.test_button.setAction_("testConnection:")
            
            # Buttons
            self.cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(280, 20, 100, 32))
            self.cancel_button.setTitle_("Cancel")
            self.cancel_button.setBezelStyle_(NSBezelStyleRounded)
            self.cancel_button.setTarget_(self)
            self.cancel_button.setAction_("cancelSettings:")
            
            self.save_button = NSButton.alloc().initWithFrame_(NSMakeRect(390, 20, 90, 32))
            self.save_button.setTitle_("Save")
            self.save_button.setBezelStyle_(NSBezelStyleRounded)
            self.save_button.setTarget_(self)
            self.save_button.setAction_("saveSettings:")
            self.save_button.setKeyEquivalent_("\r")
            
            # Add all to content view
            self.content_view.addSubview_(self.title_label)
            self.content_view.addSubview_(self.desc_label)
            self.content_view.addSubview_(self.provider_label)
            self.content_view.addSubview_(self.provider_popup)
            self.content_view.addSubview_(self.model_label)
            self.content_view.addSubview_(self.model_popup)
            self.content_view.addSubview_(self.api_key_label)
            self.content_view.addSubview_(self.api_key_field)
            self.content_view.addSubview_(self.show_key_button)
            self.content_view.addSubview_(self.help_label)
            self.content_view.addSubview_(self.link_button)
            self.content_view.addSubview_(self.status_label)
            self.content_view.addSubview_(self.test_button)
            self.content_view.addSubview_(self.cancel_button)
            self.content_view.addSubview_(self.save_button)
            
            self.window.setContentView_(self.content_view)
            self.window.makeKeyAndOrderFront_(None)
            
        except Exception as e:
            logger.error("Error opening LLM Settings: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def _update_model_list(self):
        """Update the model dropdown based on selected provider"""
        self.model_popup.removeAllItems()
        
        provider_id = self._get_selected_provider_id()
        if provider_id and provider_id in LLMService.PROVIDERS:
            models = LLMService.PROVIDERS[provider_id]['models']
            for model in models:
                self.model_popup.addItemWithTitle_(model)
            
            # Select current model if it matches
            current_model = self.llm_service.get_model()
            for i, model in enumerate(models):
                if model == current_model:
                    self.model_popup.selectItemAtIndex_(i)
                    break
    
    def _get_selected_provider_id(self):
        """Get the currently selected provider ID"""
        selected_item = self.provider_popup.selectedItem()
        if selected_item:
            return selected_item.representedObject()
        return 'openai'
    
    def _update_status(self):
        """Update the status indicator"""
        if self.llm_service.is_configured():
            provider = self.llm_service.get_provider()
            provider_name = LLMService.PROVIDERS.get(provider, {}).get('name', provider)
            self.status_label.setStringValue_(f"✓ Configured: {provider_name}")
            self.status_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.7, 0.2, 1.0))
        else:
            self.status_label.setStringValue_("⚠ Not configured - API key required")
            self.status_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.8, 0.6, 0.0, 1.0))
    
    def providerChanged_(self, sender):
        """Handle provider selection change"""
        self._update_model_list()
        
        # Update API key field for new provider
        provider_id = self._get_selected_provider_id()
        self.llm_service.set_provider(provider_id)
        
        current_key = self.llm_service.get_api_key()
        if current_key:
            self.api_key_field.setStringValue_(current_key)
        else:
            self.api_key_field.setStringValue_("")
    
    def toggleShowKey_(self, sender):
        """Toggle API key visibility"""
        # This is a simplified approach - swap between secure and normal text field
        self.is_key_visible = not self.is_key_visible
        # Note: Full implementation would swap NSSecureTextField with NSTextField
        logger.info("Toggle key visibility: %s" % self.is_key_visible)
    
    def openProviderLink_(self, sender):
        """Open the provider's API key page"""
        import subprocess
        
        provider_id = self._get_selected_provider_id()
        links = {
            'openai': 'https://platform.openai.com/api-keys',
            'anthropic': 'https://console.anthropic.com/settings/keys',
            'groq': 'https://console.groq.com/keys',
            'openrouter': 'https://openrouter.ai/keys'
        }
        
        url = links.get(provider_id, 'https://openai.com')
        subprocess.call(['open', url])
    
    def testConnection_(self, sender):
        """Test the LLM connection"""
        api_key = self.api_key_field.stringValue()
        
        if not api_key:
            self.status_label.setStringValue_("⚠ Please enter an API key first")
            self.status_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.8, 0.6, 0.0, 1.0))
            return
        
        # Save temporarily for testing
        provider_id = self._get_selected_provider_id()
        self.llm_service.set_provider(provider_id)
        self.llm_service.set_api_key(api_key)
        
        model = self.model_popup.titleOfSelectedItem()
        if model:
            self.llm_service.set_model(model)
        
        self.status_label.setStringValue_("Testing connection...")
        self.status_label.setTextColor_(NSColor.secondaryLabelColor())
        
        # Test with a simple question
        def on_result(success, response):
            from AppKit import NSApp
            
            def update_ui():
                if success:
                    self.status_label.setStringValue_("✓ Connection successful!")
                    self.status_label.setTextColor_(
                        NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.7, 0.2, 1.0)
                    )
                else:
                    self.status_label.setStringValue_(f"✗ Error: {response[:50]}")
                    self.status_label.setTextColor_(
                        NSColor.colorWithCalibratedRed_green_blue_alpha_(0.8, 0.2, 0.2, 1.0)
                    )
            
            # Schedule UI update on main thread
            NSApp.performSelectorOnMainThread_withObject_waitUntilDone_(
                "doNothing:", None, False
            )
            update_ui()
        
        self.llm_service.get_answer_async("What is 2+2? Reply with just the number.", on_result)
    
    def cancelSettings_(self, sender):
        """Cancel and close window"""
        if self.window:
            self.window.close()
    
    def saveSettings_(self, sender):
        """Save LLM settings"""
        try:
            provider_id = self._get_selected_provider_id()
            model = self.model_popup.titleOfSelectedItem()
            api_key = self.api_key_field.stringValue()
            
            self.llm_service.set_provider(provider_id)
            if model:
                self.llm_service.set_model(model)
            if api_key:
                self.llm_service.set_api_key(api_key)
            
            logger.info(f"LLM settings saved: {provider_id} / {model}")
            
            if self.window:
                self.window.close()
                
        except Exception as e:
            logger.error("Error saving LLM settings: %s" % str(e))
