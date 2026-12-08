import sys
import os
import time
import math
from PySide6.QtWidgets import QMainWindow, QApplication, QWidget, QMenu
from PySide6.QtCore import Qt, QTimer, QPoint, Signal, QSize
from PySide6.QtGui import QPainter, QColor, QPen, QCursor, QMouseEvent, QAction
from utils import get_path
from .hud import HUDRenderer

class MascotWindow(QMainWindow):
    # Signal to communicate with Coordinator
    change_language_signal = Signal(str)

    def __init__(self):
        super().__init__()

        # Window Flags for frameless and transparent
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # HUD Renderer (Neural Core)
        self.face = HUDRenderer(300, 300)

        # Central Widget (Empty, we paint directly)
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.central_widget.setAttribute(Qt.WA_TranslucentBackground)

        # State
        self.current_state = "idle"
        
        # Blink Timer (Random natural blinking)
        self.blink_timer = QTimer()
        self.blink_timer.timeout.connect(self.trigger_natural_blink)
        self.blink_timer.start(4000) 

        # Animation Loop (60 FPS)
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.update_loop)
        self.animation_timer.start(16)  # ~60 FPS

        # Mouse Tracking
        self.setMouseTracking(True)
        self.central_widget.setMouseTracking(True)

        # Dragging logic
        self.old_pos = None

        # Initial position
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        self.move(screen_geometry.width() - 350, screen_geometry.height() - 350)
        self.resize(300, 300)
        
        self.show()

    def update_loop(self):
        self.face.update()
        
        # Track Mouse Gaze (Global)
        cursor_pos = QCursor.pos()
        window_pos = self.pos()
        center = window_pos + QPoint(150, 150)
        
        dx = cursor_pos.x() - center.x()
        dy = cursor_pos.y() - center.y()
        
        # Normalize -1.0 to 1.0 (clamped)
        rx = max(-1.0, min(1.0, dx / 800.0))
        ry = max(-1.0, min(1.0, dy / 600.0))
        
        self.face.set_gaze(rx, ry)
        
        self.repaint() # Trigger paintEvent

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Center of window
        cx = self.width() / 2
        cy = self.height() / 2
        
        self.face.draw(painter, cx, cy)
        painter.end()

    def trigger_natural_blink(self):
        # Neural Pulse instead of blink
        pass 

    def load_animation(self, state):
        self.current_state = state
        self.face.state = state.upper()
        
        # Map state to face emotion
        state = state.lower()
        if "happy" in state or "listen" in state:
            self.face.set_emotion("HAPPY")
        elif "think" in state:
            self.face.set_emotion("SURPRISED") # Purple/Pink
        elif "sad" in state:
            self.face.set_emotion("SAD")
        elif "surprise" in state:
             self.face.set_emotion("SURPRISED")
        else:
            self.face.set_emotion("NEUTRAL")
            
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.pos() + delta)
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.old_pos = None

    def move_to_taskbar(self):
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        x = screen_geometry.width() - 300
        y = screen_geometry.height() - 300
        self.move(x, y)

    def set_talking(self, is_talking):
        pass # Handled by state

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        
        # Language Submenu
        lang_menu = menu.addMenu("Language")
        langs = [("English", "en"), ("Hindi", "hi"), ("Gujarati", "gu"), ("Russian", "ru"), ("French", "fr")]
        for name, code in langs:
            action = QAction(name, self)
            action.triggered.connect(lambda checked, c=code: self.change_language_signal.emit(c))
            lang_menu.addAction(action)

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(quit_action)
        menu.exec(event.globalPos())

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MascotWindow()
    sys.exit(app.exec())
