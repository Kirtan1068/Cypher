import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget
from PySide6.QtCore import Qt, QTimer, QPoint, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient, QCursor

from ui.renderer import FluidRenderer

class ParasiteWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # --- 1. Window Setup (Transparent & Frameless) ---
        self.setWindowFlags(
            Qt.FramelessWindowHint | 
            Qt.WindowStaysOnTopHint | 
            Qt.Tool # Tool window often hides from taskbar
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        
        # Size
        self.resize(300, 300)
        
        # Position (Bottom Right Default)
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.width() - 320, screen.height() - 320)
        
        # --- 2. Components ---
        self.renderer = FluidRenderer()
        self.state = "IDLE"
        
        # Animation Loop (60 FPS)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16) # ~60 FPS
        
        # Input Logic
        self.dragging = False
        self.drag_position = QPoint()
        
        # Emotion Colors
        self.colors = {
            "IDLE": "#1a1a1a", # Black/Dark Grey
            "LISTENING": "#00a8ff", # Cyan
            "THINKING": "#8c7ae6", # Purple
            "SPEAKING": "#f5f6fa", # White
            "ALERT": "#e84118" # Red
        }

    def update_animation(self):
        """Main Render Loop"""
        self.renderer.update(0.1)
        self.update() # Trigger paintEvent

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Center of the widget
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Get Path from Renderer
        path = self.renderer.get_path(center_x, center_y, self.state)
        
        # Draw Glow/Shadow
        painter.setPen(Qt.NoPen)
        
        # Main Body Gradient
        grad = QRadialGradient(center_x, center_y, 100)
        base_color = self.renderer.current_color
        grad.setColorAt(0, base_color.lighter(150))
        grad.setColorAt(1, base_color)
        
        painter.setBrush(QBrush(grad))
        painter.drawPath(path)
        
        # Rim Light (Stroke)
        pen = QPen(base_color.lighter(180), 2)
        painter.setStroke(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

    # --- Mouse Interaction ---
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.set_state("LISTENING") # Wake up on click
            event.accept()

    def mouseMoveEvent(self, event):
        if self.dragging and event.buttons() == Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.dragging = False
        # Snap logic could go here
        self.set_state("IDLE")

    # --- API ---
    def set_state(self, new_state):
        self.state = new_state
        if new_state in self.colors:
            self.renderer.set_color(self.colors[new_state])
            
    def set_amplitude(self, val):
        self.renderer.set_amplitude(val)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ParasiteWindow()
    window.show()
    sys.exit(app.exec())
