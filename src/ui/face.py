from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, QObject, Property, QSize
from PySide6.QtGui import QColor, QRadialGradient, QBrush, QPainter, QPen, QLinearGradient
import math
import random

class Eye:
    def __init__(self, x_offset):
        self.base_x = x_offset # Offset from center
        self.current_pos = QPointF(x_offset, 0)
        self.target_pos = QPointF(x_offset, 0)
        
        # Shape Params
        self.width = 100.0
        self.height = 140.0
        self.target_width = 100.0
        self.target_height = 140.0
        
        # Eyelids (0.0 = Open, 1.0 = Closed)
        self.blink_top = 0.0
        self.blink_bottom = 0.0
        self.target_blink_top = 0.0
        self.target_blink_bottom = 0.0
        
        # Physics Constants
        self.k = 0.15 # Spring stiffness
        self.damping = 0.75

    def update(self):
        # Determine blinking logic externally or here? simpler here for smooth transitions
        # Lerp towards targets
        self.blink_top += (self.target_blink_top - self.blink_top) * 0.2
        self.blink_bottom += (self.target_blink_bottom - self.blink_bottom) * 0.2
        
        # Shape smoothing
        self.width += (self.target_width - self.width) * 0.1
        self.height += (self.target_height - self.height) * 0.1
        
        # Gaze Physics (Spring)
        dx = self.target_pos.x() - self.current_pos.x()
        dy = self.target_pos.y() - self.current_pos.y()
        self.current_pos.setX(self.current_pos.x() + dx * self.k)
        self.current_pos.setY(self.current_pos.y() + dy * self.k)

class FaceRenderer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        # Two eyes
        self.left_eye = Eye(-70) # Left of center
        self.right_eye = Eye(70) # Right of center
        
        # Global State
        self.state = "IDLE"
        self.emotion = "NEUTRAL"
        
        # Audio Reactive
        self.amplitude = 0.0
        
        # Colors
        # Electric Cyan / Blue
        self.core_color = QColor(220, 255, 255) # White-ish Cyan
        self.glow_color = QColor(0, 255, 255, 150) # Bright Cyan
        self.bg_color = QColor(0, 0, 0, 0) # Transparent

    def update(self):
        self.left_eye.update()
        self.right_eye.update()
        
        # Audio reaction (Squash/Stretch based on volume)
        if self.state == "TALKING":
            stretch = self.amplitude * 40.0
            self.left_eye.target_height = 140.0 + stretch
            self.right_eye.target_height = 140.0 + stretch
            self.left_eye.target_width = 100.0 - (stretch * 0.3)
            self.right_eye.target_width = 100.0 - (stretch * 0.3)
        
    def draw(self, painter: QPainter, center_x, center_y):
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw Eyes
        self._draw_eye(painter, self.left_eye, center_x, center_y)
        self._draw_eye(painter, self.right_eye, center_x, center_y)
        
    def _draw_eye(self, painter, eye, cx, cy):
        # Calculate absolute position
        x = cx + eye.current_pos.x()
        y = cy + eye.current_pos.y()
        
        # Clip Rect for Eyelids
        # We simulate eyelids by reducing height and drawing a clipped rounded rect
        eff_h = eye.height * (1.0 - (eye.blink_top + eye.blink_bottom))
        if eff_h < 2: eff_h = 2 # Min height
        
        rect = QRectF(x - eye.width/2, y - eff_h/2, eye.width, eff_h)
        
        # Gradient for Pro Look
        grad = QRadialGradient(x, y - (eff_h * 0.2), eye.width * 0.8)
        grad.setColorAt(0.0, self.core_color) # Center Highlight
        grad.setColorAt(0.6, self.glow_color) # Main Body
        grad.setColorAt(1.0, QColor(0, 200, 255, 50)) # Soft Edge
        
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        
        # Draw Rounded Rect (Super-ellipse feel)
        radius = min(eye.width, eff_h) / 2.0
        painter.drawRoundedRect(rect, radius, radius)
        
        # Reflection/Gloss (Top right)
        if eff_h > 20:
             gloss_rect = QRectF(x + eye.width*0.15, y - eff_h*0.25, eye.width*0.25, eff_h*0.25)
             painter.setBrush(QColor(255, 255, 255, 180))
             painter.drawEllipse(gloss_rect)

    def set_gaze(self, rel_x, rel_y):
        """Look at relative position (-1.0 to 1.0)."""
        limit = 30.0
        self.left_eye.target_pos.setX(-70 + (rel_x * limit))
        self.left_eye.target_pos.setY(rel_y * limit)
        self.right_eye.target_pos.setX(70 + (rel_x * limit))
        self.right_eye.target_pos.setY(rel_y * limit)

    def blink(self, duration=150):
        # Animate blink
        self.left_eye.blink_top = 1.0
        self.left_eye.blink_bottom = 1.0
        self.right_eye.blink_top = 1.0
        self.right_eye.blink_bottom = 1.0
        
        # Reset is handled by update smoothing logic if we reset targets immediately?
        # Actually better to set targets:
        self.left_eye.target_blink_top = 1.0
        self.left_eye.target_blink_bottom = 1.0
        self.right_eye.target_blink_top = 1.0
        self.right_eye.target_blink_bottom = 1.0
        
        # Open after duration
        QTimer.singleShot(duration, self.open_eyes)
        
    def open_eyes(self):
        self.left_eye.target_blink_top = 0.0
        self.left_eye.target_blink_bottom = 0.0
        self.right_eye.target_blink_top = 0.0
        self.right_eye.target_blink_bottom = 0.0

    def set_emotion(self, emotion):
        self.emotion = emotion
        # Defaults
        self.left_eye.target_width = 100.0
        self.left_eye.target_height = 140.0
        
        if emotion == "HAPPY":
            # Squint (Bottom lid up)
            self.left_eye.target_blink_bottom = 0.5
            self.left_eye.target_blink_top = 0.0
            self.right_eye.target_blink_bottom = 0.5
            self.right_eye.target_blink_top = 0.0
        elif emotion == "SAD":
            # Droopy (Top lid down)
            self.left_eye.target_blink_top = 0.4
            self.right_eye.target_blink_top = 0.4
        elif emotion == "CONFUSED":
             # Asymm
             self.left_eye.target_blink_top = 0.2
             self.right_eye.target_blink_top = 0.0
        elif emotion == "SURPRISED":
             self.left_eye.target_height = 160.0
             self.right_eye.target_height = 160.0
        else: # Neutral
            self.open_eyes()
