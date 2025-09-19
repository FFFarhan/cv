from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider
from PyQt5.QtCore import Qt

class GestureDebugWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Gesture Debug')
        self.setFixedSize(340, 280)  # Increased height for all components
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.WindowCloseButtonHint)
        
        # Create all labels
        self.left_label = QLabel('Left Hand: None', self)
        self.right_label = QLabel('Right Hand: None', self)
        self.fps_label = QLabel('FPS: 0', self)
        self.profile_label = QLabel('Profile: Default', self)
        self.sens_label = QLabel('Sensitivity: 1.0x', self)
        
        # Set styles for labels
        for lbl in (self.left_label, self.right_label, self.fps_label):
            lbl.setStyleSheet('font-size: 16px; color: #fff; background: #23272f; padding: 10px;')
            lbl.setAlignment(Qt.AlignCenter)
        
        self.profile_label.setStyleSheet('font-size: 14px; color: #0ff; background: #23272f; padding: 6px;')
        self.profile_label.setAlignment(Qt.AlignCenter)
        
        self.sens_label.setStyleSheet('font-size: 13px; color: #aaa; background: #23272f; padding: 4px;')
        self.sens_label.setAlignment(Qt.AlignCenter)
        
        # Create sensitivity slider
        self.sens_slider = QSlider(Qt.Horizontal)
        self.sens_slider.setMinimum(10)
        self.sens_slider.setMaximum(100)
        self.sens_slider.setValue(10)
        self.sens_slider.setTickInterval(10)
        self.sens_slider.setSingleStep(1)
        self.sens_slider.setStyleSheet('background: #23272f;')
        self.sens_slider.valueChanged.connect(self.update_sens_label)
        
        # Create layouts
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.left_label)
        main_layout.addWidget(self.right_label)
        main_layout.addWidget(self.fps_label)
        main_layout.addWidget(self.profile_label)
        main_layout.addWidget(self.sens_label)
        
        # Sensitivity slider layout
        sens_layout = QHBoxLayout()
        sens_layout.addWidget(QLabel('1x', self))
        sens_layout.addWidget(self.sens_slider)
        sens_layout.addWidget(QLabel('10x', self))
        main_layout.addLayout(sens_layout)
        
        self.setLayout(main_layout)
        self.setStyleSheet('background: #23272f;')

    def set_profile(self, profile_name):
        """Update the displayed profile name"""
        self.profile_label.setText(f'Profile: {profile_name}')
    
    def update_sens_label(self):
        """Update sensitivity label when slider changes"""
        val = self.sens_slider.value() / 10.0
        self.sens_label.setText(f'Sensitivity: {val:.1f}x')
        
    def get_sensitivity(self):
        """Get current sensitivity value"""
        return self.sens_slider.value() / 10.0
        
    def set_gestures(self, left, right):
        """Update displayed gestures"""
        self.left_label.setText(f'Left Hand: {left}')
        self.right_label.setText(f'Right Hand: {right}')
    
    def set_fps(self, fps):
        """Update FPS display"""
        self.fps_label.setText(f'FPS: {fps:.1f}')
    
    def closeEvent(self, event):
        """Handle window close event"""
        event.ignore()
        self.hide()