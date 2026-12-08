import math
import random
from PySide6.QtCore import QPointF, QTimer, Qt, QObject, Signal
from PySide6.QtGui import QPainterPath, QColor, QRadialGradient, QBrush

class FluidRenderer(QObject):
    """
    Procedural Organic Blob Renderer.
    Uses Math (Sine waves) to deform a circle into a living entitiy.
    """
    
    def __init__(self):
        super().__init__()
        self.num_points = 12  # Number of vertices for the blob
        self.base_radius = 50
        self.time = 0.0
        self.amplitude = 0.0  # Current audio level (0.0 to 1.0)
        self.target_color = QColor(0, 0, 0, 200) # Default: Glassy Black
        self.current_color = QColor(0, 0, 0, 200)
        
        # State Params
        self.noise_intensity = 5.0
        self.rotation_speed = 0.02
        self.pulse_speed = 0.05
        
        # Internal State
        self.points = [0.0] * self.num_points
        self.phase_offsets = [random.uniform(0, math.pi * 2) for _ in range(self.num_points)]

    def update(self, dt):
        """Advance animation frame."""
        self.time += dt
        
        # Color Interpolation (Simple Lerp)
        r = self.current_color.red() + (self.target_color.red() - self.current_color.red()) * 0.1
        g = self.current_color.green() + (self.target_color.green() - self.current_color.green()) * 0.1
        b = self.current_color.blue() + (self.target_color.blue() - self.current_color.blue()) * 0.1
        a = self.current_color.alpha() + (self.target_color.alpha() - self.current_color.alpha()) * 0.1
        self.current_color = QColor(int(r), int(g), int(b), int(a))

    def get_path(self, center_x, center_y, state="IDLE"):
        """Returns the QPainterPath for the current frame."""
        path = QPainterPath()
        
        # Calculate dynamic radius based on state
        radius = self.base_radius
        
        # Modulation based on State
        if state == "SPEAKING":
            # Expand with amplitude
            radius += self.amplitude * 20
            self.noise_intensity = 2.0 + (self.amplitude * 10.0)
        elif state == "LISTENING":
            # Spiky
            self.noise_intensity = 15.0
        elif state == "THINKING":
            # Fast turbulence
            self.noise_intensity = 5.0
            
        points_xy = []
        
        for i in range(self.num_points):
            angle = (math.pi * 2 * i) / self.num_points
            
            # Organic Noise Function
            # Base Pulse
            offset = math.sin(self.time * self.pulse_speed + self.phase_offsets[i]) * 5
            
            # Audio/State Reaction
            noise = math.sin(self.time * 5 + (i * 2)) * self.noise_intensity
            if state == "LISTENING":
                 noise = abs(noise) # Spikes only outward
            
            final_r = radius + offset + noise
            
            x = center_x + math.cos(angle + self.time * self.rotation_speed) * final_r
            y = center_y + math.sin(angle + self.time * self.rotation_speed) * final_r
            points_xy.append(QPointF(x, y))
            
        # Smooth Curve (Catmull-Rom or Cubic Bezier approximation)
        # For simplicity, we use quadTo or cubicTo between points
        if points_xy:
            path.moveTo(points_xy[0])
            for i in range(len(points_xy)):
                p1 = points_xy[i]
                p2 = points_xy[(i + 1) % len(points_xy)]
                
                # Midpoint for quadratic bezier (smoother blob)
                mid = (p1 + p2) / 2
                path.quadTo(p1, mid)
                
        return path

    # --- State Setters ---
    def set_color(self, hex_color, alpha=220):
        c = QColor(hex_color)
        c.setAlpha(alpha)
        self.target_color = c
        
    def set_amplitude(self, level):
        self.amplitude = level
