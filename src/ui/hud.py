from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, QObject, QPoint
from PySide6.QtGui import QColor, QRadialGradient, QBrush, QPainter, QPen, QConicalGradient, QFont
import math
import random
import time

class Particle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.life = 1.0
        self.vx = random.uniform(-1, 1)
        self.vy = random.uniform(-1, 1)

class HUDRenderer:
    """
    Sci-Fi 'Arc Reactor' / 'Neural Core' Interface.
    Focuses on rotation, symmetry, and data visualization.
    """
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.center = QPointF(width/2, height/2)
        
        # State
        self.state = "IDLE"
        self.amplitude = 0.0
        self.time = 0.0
        
        # Rings State
        self.ring_rotation_1 = 0.0
        self.ring_rotation_2 = 0.0
        self.ring_rotation_3 = 0.0
        
        # Particles
        self.particles = []
        
        # Colors
        self.primary = QColor(0, 255, 255) # Cyan
        self.secondary = QColor(180, 0, 255) # Purple
        self.accent = QColor(255, 255, 255) # White
        self.bg_glow = QColor(0, 0, 0, 100)

    def update(self):
        self.time += 0.05
        
        # Rotate Rings
        speed_mult = 1.0
        if self.state == "THINKING": speed_mult = 5.0
        if self.state == "LISTENING": speed_mult = 0.5
        
        self.ring_rotation_1 += 2.0 * speed_mult
        self.ring_rotation_2 -= 1.5 * speed_mult
        self.ring_rotation_3 += 0.5 * speed_mult
        
        # Update Particles
        if self.state == "THINKING" or self.state == "TALKING":
            if random.random() > 0.8:
                self.particles.append(Particle(self.center.x(), self.center.y()))
        
        for p in self.particles[:]:
            p.x += p.vx
            p.y += p.vy
            p.life -= 0.05
            if p.life <= 0:
                self.particles.remove(p)

    def set_emotion(self, emotion):
        # Map emotions to colors/speeds
        if emotion == "HAPPY":
            self.primary = QColor(0, 255, 100) # Greenish Cyan
        elif emotion == "CONFUSED":
            self.primary = QColor(255, 100, 0) # Orange
        elif emotion == "SAD":
            self.primary = QColor(0, 100, 255) # Deep Blue
        elif emotion == "SURPRISED":
            self.primary = QColor(255, 0, 255) # Pink
        else: # NEUTRAL
            self.primary = QColor(0, 255, 255) # Cyan

    def set_gaze(self, x, y):
        # HUD doesn't gaze, but maybe shifts perspective?
        pass

    def draw(self, painter: QPainter, cx, cy):
        painter.setRenderHint(QPainter.Antialiasing)
        self.center = QPointF(cx, cy)
        
        # 1. Background Glow (Core)
        grad = QRadialGradient(cx, cy, 100)
        grad.setColorAt(0.0, QColor(0, 0, 0, 0)) # Hollow center?
        grad.setColorAt(0.5, QColor(self.primary.red(), self.primary.green(), self.primary.blue(), 50))
        grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(cx - 100, cy - 100, 200, 200)
        
        # 2. Outer Data Ring (Static scale, Rotating)
        self._draw_arc_ring(painter, cx, cy, 110, self.ring_rotation_1, 3, self.primary)
        
        # 3. Middle Ring (Counter Rotate)
        self._draw_arc_ring(painter, cx, cy, 90, self.ring_rotation_2, 6, self.secondary)
        
        # 4. Inner Ring (Fast)
        self._draw_arc_ring(painter, cx, cy, 70, self.ring_rotation_3, 2, self.primary)
        
        # 5. Core Visualizer (Audio Reactive)
        self._draw_core(painter, cx, cy)
        
        # 6. Particles
        painter.setPen(Qt.NoPen)
        for p in self.particles:
            alpha = int(p.life * 255)
            c = QColor(self.primary)
            c.setAlpha(alpha)
            painter.setBrush(c)
            painter.drawEllipse(p.x, p.y, 4, 4)

    def _draw_arc_ring(self, painter, cx, cy, radius, rotation, segments, color):
        pen = QPen(color)
        pen.setWidth(2)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        
        rect = QRectF(cx - radius, cy - radius, radius*2, radius*2)
        
        span = (360 / segments) - 10 # 10 deg gap
        start = rotation
        
        for i in range(segments):
            angle = start + (i * (360/segments))
            # Modulate alpha for "scanning" effect
            alpha = 150 + int(math.sin(self.time + i)*100)
            c = QColor(color)
            c.setAlpha(max(50, min(255, alpha)))
            pen.setColor(c)
            painter.setPen(pen)
            
            painter.drawArc(rect, int(angle * 16), int(span * 16))

    def _draw_core(self, painter, cx, cy):
        # Hexagon or Circle?
        # Let's do a central "Eye" of audio
        
        radius = 30 + (self.amplitude * 50) # Pulse with audio
        
        c = QColor(self.primary)
        c.setAlpha(200)
        painter.setBrush(c)
        painter.setPen(Qt.NoPen)
        
        painter.drawEllipse(cx - radius, cy - radius, radius*2, radius*2)
        
        # Core highlight
        painter.setBrush(QColor(255, 255, 255, 200))
        painter.drawEllipse(cx - 10, cy - 10, 20, 20)
