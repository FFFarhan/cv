from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QGridLayout, QMessageBox
)
from PyQt5.QtCore import Qt
import json
import os

class CustomMappingDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Custom Mapping")
        self.setFixedSize(500, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: #23272f;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit {
                background-color: #2d333b;
                border: 1px solid #444c56;
                border-radius: 4px;
                padding: 5px;
                color: #ffffff;
            }
            QComboBox {
                background-color: #2d333b;
                border: 1px solid #444c56;
                border-radius: 4px;
                padding: 5px;
                color: #ffffff;
            }
            QPushButton {
                background-color: #347d39;
                border: 1px solid #46954a;
                border-radius: 4px;
                padding: 8px 16px;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #46954a;
            }
        """)

        layout = QVBoxLayout(self)
        
        # Profile Name
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Profile Name:"))
        self.name_edit = QLineEdit()
        name_layout.addWidget(self.name_edit)
        layout.addLayout(name_layout)

        # Description
        desc_layout = QHBoxLayout()
        desc_layout.addWidget(QLabel("Description:"))
        self.desc_edit = QLineEdit()
        desc_layout.addWidget(self.desc_edit)
        layout.addLayout(desc_layout)

        # Gesture Mappings
        layout.addWidget(QLabel("Gesture Mappings:"))
        
        grid = QGridLayout()
        self.mapping_inputs = {}
        
        gestures = [
            'Open Palm',
            'Fist',
            'Point',
            'Victory',
            'Thumb Up',
            'OK',
            'Three Fingers',
            'Four Fingers'
        ]

        common_keys = [
            'None',
            'w', 'a', 's', 'd',  # Movement
            'space', 'shift', 'ctrl',  # Common actions
            'left', 'right',  # Mouse clicks
            'q', 'e', 'r', 'f',  # Action keys
            '1', '2', '3', '4'  # Number keys
        ]

        for i, gesture in enumerate(gestures):
            label = QLabel(gesture + ":")
            combo = QComboBox()
            combo.addItems(common_keys)
            combo.setEditable(True)  # Allow custom key input
            grid.addWidget(label, i, 0)
            grid.addWidget(combo, i, 1)
            self.mapping_inputs[gesture] = combo

        layout.addLayout(grid)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save Profile")
        save_button.clicked.connect(self.save_mapping)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        cancel_button.setStyleSheet("""
            background-color: #4f4f4f;
            border: 1px solid #5f5f5f;
        """)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def save_mapping(self):
        name = self.name_edit.text().strip()
        desc = self.desc_edit.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Error", "Please enter a profile name.")
            return

        # Create mapping dictionary
        mapping = {gesture: combo.currentText() if combo.currentText() != 'None' else None
                  for gesture, combo in self.mapping_inputs.items()}
        mapping['None'] = None  # Add required None gesture

        # Create profile data
        profile_data = {
            "name": name,
            "description": desc,
            "gesture_map": mapping
        }

        # Save to file
        try:
            config_dir = "config"
            if not os.path.exists(config_dir):
                os.makedirs(config_dir)
            
            filename = os.path.join(config_dir, f"{name.lower().replace(' ', '_')}_profile.json")
            with open(filename, 'w') as f:
                json.dump(profile_data, f, indent=4)
            
            QMessageBox.information(self, "Success", f"Profile '{name}' saved successfully!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save profile: {str(e)}")