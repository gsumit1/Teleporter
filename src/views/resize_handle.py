"""
Resize Handle View
Custom view for handling window resize via mouse drag
"""

import logging
from AppKit import (
    NSView, NSColor, NSBezierPath, NSCursor, NSEvent
)
from Foundation import NSMakePoint
import objc

logger = logging.getLogger(__name__)


class ResizeHandleView(NSView):
    """Custom view for handling window resize via mouse drag"""
    
    def initWithFrame_controller_(self, frame, controller):
        self = objc.super(ResizeHandleView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.controller = controller
        self.is_dragging = False
        self.drag_start_point = None
        self.initial_window_frame = None
        return self
    
    def drawRect_(self, rect):
        """Draw resize handle indicator"""
        # Draw three diagonal lines in the corner
        NSColor.colorWithCalibratedWhite_alpha_(0.5, 0.3).set()
        path = NSBezierPath.bezierPath()
        path.setLineWidth_(1.0)
        
        # Three lines
        for i in range(3):
            offset = (i + 1) * 3
            path.moveToPoint_(NSMakePoint(self.bounds().size.width - offset, 0))
            path.lineToPoint_(NSMakePoint(self.bounds().size.width, offset))
        
        path.stroke()
    
    def mouseEntered_(self, event):
        """Change cursor when hovering over resize handle"""
        cursor = NSCursor.alloc().initWithImage_hotSpot_(
            NSCursor.closedHandCursor().image(),
            NSMakePoint(8, 8)
        )
        cursor.push()
    
    def mouseExited_(self, event):
        """Restore cursor when leaving resize handle"""
        NSCursor.pop()
    
    def mouseDown_(self, event):
        """Start resize drag"""
        self.is_dragging = True
        self.drag_start_point = NSEvent.mouseLocation()
        self.initial_window_frame = self.controller.window.frame()
    
    def mouseDragged_(self, event):
        """Handle resize drag"""
        if not self.is_dragging:
            return
        
        # Import constants here to avoid circular dependency
        import sys
        import os
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
        from constants import WINDOW_MIN_WIDTH, WINDOW_MAX_WIDTH, WINDOW_MIN_HEIGHT, WINDOW_MAX_HEIGHT
        
        current_point = NSEvent.mouseLocation()
        delta_x = current_point.x - self.drag_start_point.x
        delta_y = current_point.y - self.drag_start_point.y
        
        # Calculate new size
        new_width = max(WINDOW_MIN_WIDTH, min(WINDOW_MAX_WIDTH, 
                       self.initial_window_frame.size.width + delta_x))
        new_height = max(WINDOW_MIN_HEIGHT, min(WINDOW_MAX_HEIGHT, 
                        self.initial_window_frame.size.height - delta_y))
        
        # Update window size
        self.controller._resize_window(int(new_width), int(new_height))
    
    def mouseUp_(self, event):
        """End resize drag"""
        self.is_dragging = False
        self.drag_start_point = None
        self.initial_window_frame = None
    
    def updateTrackingAreas(self):
        """Update tracking areas for mouse enter/exit"""
        from AppKit import NSTrackingArea, NSTrackingMouseEnteredAndExited, NSTrackingActiveAlways
        
        # Remove old tracking areas
        for area in self.trackingAreas():
            self.removeTrackingArea_(area)
        
        # Add new tracking area
        tracking_area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            self.bounds(),
            NSTrackingMouseEnteredAndExited | NSTrackingActiveAlways,
            self,
            None
        )
        self.addTrackingArea_(tracking_area)
