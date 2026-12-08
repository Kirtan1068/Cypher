"""
Cypher - Production UI
Action timeline, compact state, professional command palette.
"""
import sys
import os
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QScrollArea, QPushButton, QFrame,
    QSizePolicy, QGraphicsOpacityEffect
)
from PySide6.QtCore import Qt, Signal, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont

class ThemeManager:
    DARK = "dark"
    LIGHT = "light"
    
    def __init__(self):
        self.current_theme = self.DARK
        
    def load_stylesheet(self, theme=None):
        if theme:
            self.current_theme = theme
        theme_file = f"styles_{self.current_theme}.qss"
        theme_path = os.path.join(os.path.dirname(__file__), theme_file)
        try:
            with open(theme_path, "r") as f:
                return f.read()
        except FileNotFoundError:
            return ""
    
    def toggle(self):
        self.current_theme = self.LIGHT if self.current_theme == self.DARK else self.DARK
        return self.current_theme

class StatusBar(QFrame):
    """Minimal, informative top bar"""
    theme_toggled = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.setObjectName("StatusBar")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 0, 24, 0)
        layout.setSpacing(16)
        
        # Dynamic status text
        self.status_label = QLabel("Cypher · Listening for voice or gesture")
        self.status_label.setObjectName("StatusText")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
        # Minimal monochrome indicators
        self.voice_indicator = QLabel("🎤")
        self.voice_indicator.setObjectName("Indicator")
        self.voice_indicator.setProperty("active", True)
        self.voice_indicator.setFixedWidth(24)
        layout.addWidget(self.voice_indicator)
        
        self.vision_indicator = QLabel("👁")
        self.vision_indicator.setObjectName("Indicator")
        self.vision_indicator.setProperty("active", False)
        self.vision_indicator.setFixedWidth(24)
        layout.addWidget(self.vision_indicator)
        
        # Theme toggle
        self.theme_btn = QPushButton("🌙")
        self.theme_btn.setObjectName("ThemeToggle")
        self.theme_btn.clicked.connect(self.on_theme_toggle)
        layout.addWidget(self.theme_btn)
        
    def set_status(self, message: str):
        self.status_label.setText(f"Cypher · {message}")
    
    def on_theme_toggle(self):
        current = self.theme_btn.text()
        new_icon = "☀️" if current == "🌙" else "🌙"
        self.theme_btn.setText(new_icon)
        theme = "light" if new_icon == "🌙" else "dark"
        self.theme_toggled.emit(theme)

class CompactContextPanel(QFrame):
    """Compact system state - no conversation"""
    def __init__(self):
        super().__init__()
        self.setObjectName("ContextPanel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QLabel("Current Context")
        header.setObjectName("ContextHeader")
        layout.addWidget(header)
        
        # Compact sections
        self.add_compact_section("ACTIVE APP", "— none —")
        self.app_value = self.findChild(QLabel, "app_value")
        
        self.add_compact_section("RECENT ACTIONS", "• Waiting")
        self.actions_value = self.findChild(QLabel, "actions_value")
        
        self.add_compact_section("FILES", "— none —")
        self.files_value = self.findChild(QLabel, "files_value")
        
        self.add_compact_section("TASKS", "— idle —")
        self.tasks_value = self.findChild(QLabel, "tasks_value")
        
        layout.addStretch()
        
        # System details (collapsed)
        self.system_toggle = QPushButton("▶ System")
        self.system_toggle.setObjectName("SystemToggle")
        self.system_toggle.clicked.connect(self.toggle_system)
        layout.addWidget(self.system_toggle)
        
        self.system_panel = QWidget()
        self.system_panel.setObjectName("SystemPanel")
        self.system_panel.setVisible(False)
        sys_layout = QVBoxLayout(self.system_panel)
        sys_layout.setContentsMargins(20, 8, 20, 8)
        
        self.cpu_label = QLabel("CPU: --")
        self.cpu_label.setObjectName("SystemStat")
        sys_layout.addWidget(self.cpu_label)
        
        self.ram_label = QLabel("RAM: --")
        self.ram_label.setObjectName("SystemStat")
        sys_layout.addWidget(self.ram_label)
        
        layout.addWidget(self.system_panel)

    def add_compact_section(self, title, default_value):
        title_label = QLabel(title)
        title_label.setObjectName("StateLabel")
        self.layout().addWidget(title_label)
        
        value_label = QLabel(default_value)
        value_label.setObjectName("StateValue")
        value_label.setWordWrap(True)
        # Store reference by creating unique object name
        ref_name = f"{title.lower().replace(' ', '_')}_value"
        value_label.setObjectName(ref_name)
        setattr(self, ref_name, value_label)
        self.layout().addWidget(value_label)
    
    def toggle_system(self):
        visible = self.system_panel.isVisible()
        self.system_panel.setVisible(not visible)
        self.system_toggle.setText("▼ System" if not visible else "▶ System")
    
    def update_app(self, app):
        self.app_value.setText(app if app else "— none —")
    
    def add_action(self, action):
        current = self.actions_value.text()
        if current == "• Waiting":
            self.actions_value.setText(f"• {action}")
        else:
            lines = current.split('\n')
            if len(lines) >= 3:
                lines = lines[-2:]
            lines.append(f"• {action}")
            self.actions_value.setText('\n'.join(lines))
    
    def update_system_stats(self, cpu, ram):
        self.cpu_label.setText(f"CPU: {cpu:.0f}%")
        self.ram_label.setText(f"RAM: {ram:.0f}%")

class TimelineEntry(QFrame):
    """Single timeline entry with professional layout"""
    def __init__(self, source, text, timestamp=None):
        super().__init__()
        self.setObjectName("TimelineEntry")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 8, 28, 8)
        layout.setSpacing(14)
        
        # Timestamp (subtle, monospace)
        if timestamp is None:
            timestamp = datetime.now().strftime("%H:%M")
        time_label = QLabel(timestamp)
        time_label.setObjectName("TimelineTime")
        time_label.setFixedWidth(40)
        time_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(time_label)
        
        # Source indicator
        source_label = QLabel(source)
        source_label.setObjectName("TimelineSource")
        source_label.setFixedWidth(55)
        layout.addWidget(source_label)
        
        # Message
        msg_label = QLabel(text)
        msg_label.setObjectName("TimelineText")
        msg_label.setWordWrap(True)
        layout.addWidget(msg_label, stretch=1)

class ActionTimeline(QFrame):
    """Vertical action timeline - production core"""
    def __init__(self):
        super().__init__()
        self.setObjectName("Timeline")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.container = QWidget()
        self.container.setObjectName("TimelineContainer")
        self.timeline_layout = QVBoxLayout(self.container)
        self.timeline_layout.setSpacing(0)
        self.timeline_layout.setContentsMargins(0, 16, 0, 16)
        
        # Idle state
        self.idle_label = QLabel("No active tasks\nSay a command or use a gesture to begin")
        self.idle_label.setObjectName("IdleState")
        self.idle_label.setAlignment(Qt.AlignCenter)
        self.idle_label.setWordWrap(True)
        self.timeline_layout.addWidget(self.idle_label)
        
        self.timeline_layout.addStretch()
        
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)
        
        self.has_entries = False
    
    def add_user_command(self, text):
        if not self.has_entries:
            self.idle_label.setVisible(False)
            self.has_entries = True
        
        entry = TimelineEntry("You", text)
        self.timeline_layout.insertWidget(self.timeline_layout.count() - 1, entry)
        self.scroll_to_bottom()
    
    def add_cypher_action(self, text):
        entry = TimelineEntry("Cypher", text)
        self.timeline_layout.insertWidget(self.timeline_layout.count() - 1, entry)
        self.scroll_to_bottom()
    
    def add_system_event(self, text):
        entry = TimelineEntry("System", text)
        self.timeline_layout.insertWidget(self.timeline_layout.count() - 1, entry)
        self.scroll_to_bottom()
    
    def scroll_to_bottom(self):
        QTimer.singleShot(50, lambda: self.scroll.verticalScrollBar().setValue(
            self.scroll.verticalScrollBar().maximum()
        ))

class CommandPalette(QFrame):
    """Professional command palette"""
    command_entered = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.setObjectName("CommandPalette")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 16, 28, 16)
        layout.setSpacing(6)
        
        # Input
        self.input = QLineEdit()
        self.input.setObjectName("PaletteInput")
        self.input.setPlaceholderText("⌘ Type or say a command...")
        self.input.returnPressed.connect(self.on_submit)
        layout.addWidget(self.input)
        
        # Subtle examples
        examples = QLabel("Examples: open chrome · fix this code · explain diagram")
        examples.setObjectName("PaletteHint")
        layout.addWidget(examples)
    
    def on_submit(self):
        text = self.input.text().strip()
        if text:
            self.command_entered.emit(text)
            self.input.clear()

class MainWindow(QMainWindow):
    """Production Cypher UI"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Cypher")
        self.resize(1100, 750)
        
        self.theme_manager = ThemeManager()
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Top bar
        self.status_bar = StatusBar()
        self.status_bar.theme_toggled.connect(self.apply_theme)
        main_layout.addWidget(self.status_bar)
        
        # Middle: Context + Timeline
        middle = QWidget()
        middle_layout = QHBoxLayout(middle)
        middle_layout.setContentsMargins(0, 0, 0, 0)
        middle_layout.setSpacing(0)
        
        self.context_panel = CompactContextPanel()
        middle_layout.addWidget(self.context_panel)
        
        self.timeline = ActionTimeline()
        middle_layout.addWidget(self.timeline, stretch=1)
        
        main_layout.addWidget(middle, stretch=1)
        
        # Command palette
        self.command_palette = CommandPalette()
        self.command_palette.command_entered.connect(self.handle_command)
        main_layout.addWidget(self.command_palette)
        
        self.apply_theme(self.theme_manager.current_theme)
    
    def apply_theme(self, theme):
        stylesheet = self.theme_manager.load_stylesheet(theme)
        self.setStyleSheet(stylesheet)
    
    def handle_command(self, text):
        """Handle user command"""
        self.timeline.add_user_command(text)
        self.status_bar.set_status("Thinking...")
        self.context_panel.add_action(f"Received: {text[:30]}...")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    window = MainWindow()
    window.show()
    
    # Demo timeline
    QTimer.singleShot(1000, lambda: window.timeline.add_user_command("Summarize what's on my screen"))
    QTimer.singleShot(1500, lambda: window.timeline.add_cypher_action("Analyzing screen..."))
    QTimer.singleShot(2000, lambda: window.timeline.add_cypher_action("Found: browser with article"))
    QTimer.singleShot(2500, lambda: window.timeline.add_cypher_action("Summary ready"))
    
    sys.exit(app.exec())
