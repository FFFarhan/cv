import sys
import game_gestures
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QPushButton, QLabel, QTextEdit, QStyleFactory
)
from custom_mapping_dialog import CustomMappingDialog
from PyQt5.QtCore import Qt
import subprocess

class GestureControlLauncher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gesture Control Launcher")
        self.setFixedSize(400, 500)
        
        # Set dark theme
        self.setStyle(QStyleFactory.create('Fusion'))
        self.setStyleSheet("""
            QMainWindow {
                background-color: #23272f;
            }
            QWidget {
                background-color: #23272f;
                color: #ffffff;
            }
            QComboBox {
                background-color: #2d333b;
                border: 1px solid #444c56;
                border-radius: 4px;
                padding: 5px;
                min-width: 200px;
                color: #ffffff;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: url(none);
                border: none;
            }
            QPushButton {
                background-color: #347d39;
                border: 1px solid #46954a;
                border-radius: 4px;
                padding: 8px 16px;
                color: #ffffff;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #46954a;
            }
            QTextEdit {
                background-color: #2d333b;
                border: 1px solid #444c56;
                border-radius: 4px;
                padding: 8px;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
                font-size: 14px;
            }
        """)

        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("Gesture Control System")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #58a6ff;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Profile selector
        layout.addWidget(QLabel("Select Game Profile:"))
        self.profile_selector = QComboBox()
        self.profile_selector.addItems(game_gestures.list_profiles())
        self.profile_selector.currentTextChanged.connect(self.update_profile_description)
        layout.addWidget(self.profile_selector)

        # Profile description
        layout.addWidget(QLabel("Profile Description:"))
        self.description_text = QTextEdit()
        self.description_text.setReadOnly(True)
        self.description_text.setFixedHeight(100)
        layout.addWidget(self.description_text)

        # Controls description
        layout.addWidget(QLabel("Gesture Controls:"))
        self.controls_text = QTextEdit()
        self.controls_text.setReadOnly(True)
        self.controls_text.setFixedHeight(150)
        layout.addWidget(self.controls_text)

        # Buttons layout
        button_layout = QHBoxLayout()
        
        # Create Custom Profile button
        self.create_profile_button = QPushButton("Create Custom Profile")
        self.create_profile_button.clicked.connect(self.create_custom_profile)
        self.create_profile_button.setStyleSheet("""
            background-color: #238636;
            border: 1px solid #2ea043;
        """)
        button_layout.addWidget(self.create_profile_button)
        
        # Launch button
        self.launch_button = QPushButton("Launch Gesture Control")
        self.launch_button.clicked.connect(self.launch_gesture_control)
        button_layout.addWidget(self.launch_button)
        
        layout.addLayout(button_layout)

        # Initialize with first profile
        self.update_profile_description(self.profile_selector.currentText())

    def update_profile_description(self, profile_name):
        profile = game_gestures.get_profile(profile_name)
        if profile:
            self.description_text.setText(profile.description)
            
            # Format controls description
            controls_text = "Gesture Mappings:\n\n"
            for gesture, action in profile.gesture_map.items():
                if gesture != 'None' and action is not None:
                    controls_text += f"• {gesture}: {action.upper()}\n"
            self.controls_text.setText(controls_text)

    def create_custom_profile(self):
        dialog = CustomMappingDialog(self)
        if dialog.exec_():
            # Refresh the profile list
            current = self.profile_selector.currentText()
            self.profile_selector.clear()
            self.profile_selector.addItems(game_gestures.list_profiles())
            # Try to restore the previous selection
            index = self.profile_selector.findText(current)
            if index >= 0:
                self.profile_selector.setCurrentIndex(index)
            self.update_profile_description(self.profile_selector.currentText())

    def launch_gesture_control(self):
        selected_profile = self.profile_selector.currentText()
        try:
            subprocess.Popen([sys.executable, "metalstorm_gesture_control.py", selected_profile])
            self.close()
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Error", f"Failed to launch gesture control: {str(e)}")

def main():
    app = QApplication(sys.argv)
    window = GestureControlLauncher()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()