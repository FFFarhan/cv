import cv2
import mediapipe as mp
import numpy as np
import keyboard
import pyautogui
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QSlider
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCloseEvent
import sys
import threading
import ctypes
import ctypes.wintypes
import time
from collections import deque

# --- ctypes definitions for raw mouse input ---
PUL = ctypes.POINTER(ctypes.c_ulong)
class KeyBdInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.wintypes.WORD),
                ("wScan", ctypes.wintypes.WORD),
                ("dwFlags", ctypes.wintypes.DWORD),
                ("time", ctypes.wintypes.DWORD),
                ("dwExtraInfo", PUL)]

class HardwareInput(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.wintypes.DWORD),
                ("wParamL", ctypes.wintypes.WORD),
                ("wParamH", ctypes.wintypes.WORD)]

class MouseInput(ctypes.Structure):
    _fields_ = [("dx", ctypes.wintypes.LONG),
                ("dy", ctypes.wintypes.LONG),
                ("mouseData", ctypes.wintypes.DWORD),
                ("dwFlags", ctypes.wintypes.DWORD),
                ("time", ctypes.wintypes.DWORD),
                ("dwExtraInfo", PUL)]

class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput),
                 ("mi", MouseInput),
                 ("hi", HardwareInput)]

class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.wintypes.DWORD),
                ("ii", Input_I)]

# Constants
INPUT_MOUSE = 0
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_MOVE = 0x0001
# --- End of ctypes definitions ---

# Helper: Move mouse using raw input
def move_mouse_raw(x, y):
    screen_width, screen_height = pyautogui.size()
    nx = int(x * 65535 / screen_width)
    ny = int(y * 65535 / screen_height)
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    ii_.mi = MouseInput(nx, ny, 0, MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_MOVE, 0, ctypes.pointer(extra))
    command = Input(INPUT_MOUSE, ii_)
    ctypes.windll.user32.SendInput(1, ctypes.pointer(command), ctypes.sizeof(command))

import game_gestures

# Load default game profile
current_profile = game_gestures.get_profile('metalstorm')
if current_profile is None:
    print('Warning: Default profile not found, using fallback mappings')
    # Fallback gesture mapping
    GESTURE_ACTIONS = {
        'Open Palm': 'w',            # Accelerate
        'Fist': 's',                # Airbrake
        'Point': 'left',            # Gun (left click)
        'Victory': 'right',         # Missile (right click)
        'Thumb Up': 'f',            # flares
        'OK': 'q',                  # Weapon Switch
        'Three Fingers': '1',       # Switch 1
        'Four Fingers': '2',        # Switch 2
        'None': None
    }
else:
    GESTURE_ACTIONS = current_profile.gesture_map

# Helper: Classify gesture from hand landmarks
# Returns gesture name
# (This is a simple rule-based classifier for demo purposes)
def classify_gesture(hand_landmarks):
    if hand_landmarks is None:
        return 'None'
    tips = [4, 8, 12, 16, 20]
    mcp = [2, 5, 9, 13, 17]
    lm = hand_landmarks.landmark
    fingers = []
    # Thumb
    fingers.append(lm[tips[0]].x < lm[mcp[0]].x if lm[2].x < lm[0].x else lm[tips[0]].x > lm[mcp[0]].x)
    # Other fingers
    for i in range(1, 5):
        fingers.append(lm[tips[i]].y < lm[mcp[i]].y)
    up = fingers.count(True)
    # Gesture rules
    if up == 5:
        return 'Open Palm'
    if up == 0:
        return 'Fist'
    if fingers[1] and not any(fingers[i] for i in [0,2,3,4]):
        return 'Point'
    if fingers[1] and fingers[2] and not any(fingers[i] for i in [0,3,4]):
        return 'Victory'
    if fingers[0] and not any(fingers[1:]):
        return 'Thumb Up'
    if fingers[0] and fingers[1] and not any(fingers[2:]):
        # Check if thumb and index are touching (OK sign)
        dist = np.linalg.norm(np.array([lm[4].x, lm[4].y]) - np.array([lm[8].x, lm[8].y]))
        if dist < 0.07:
            return 'OK'
    if fingers[1] and fingers[2] and fingers[3] and not fingers[0] and not fingers[4]:
        return 'Three Fingers'
    if fingers[1] and fingers[2] and fingers[3] and fingers[4] and not fingers[0]:
        return 'Four Fingers'
    return 'None'

# Helper: Send mapped action
# action: 'w', 's', 'left', 'right', '3', 'q', '1', '2'
def send_action(action, pressed_set, hand_id):
    if action is None:
        return
    if action in ['left', 'right']:
        # Mouse click
        if action not in pressed_set:
            pyautogui.mouseDown(button=action)
            pressed_set.add(action)
    else:
        if action not in pressed_set:
            keyboard.press(action)
            pressed_set.add(action)

def release_action(action, pressed_set):
    if action is None:
        return
    if action in pressed_set:
        if action in ['left', 'right']:
            pyautogui.mouseUp(button=action)
        else:
            keyboard.release(action)
        pressed_set.remove(action)

class GestureDebugWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Gesture Debug')
        self.setFixedSize(340, 320)  # Increased height for blink control
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.WindowCloseButtonHint)
        
        # Create all labels
        self.left_label = QLabel('Left Hand: None', self)
        self.right_label = QLabel('Right Hand: None', self)
        self.fps_label = QLabel('FPS: 0', self)
        
        # Eye blink status labels
        self.left_eye_label = QLabel('Left Eye: Open', self)
        self.right_eye_label = QLabel('Right Eye: Open', self)
        
        from PyQt5.QtWidgets import QCheckBox
        self.profile_label = QLabel('Profile: Default', self)
        self.sens_label = QLabel('Sensitivity: 1.0x', self)
        
        # Set styles for labels
        for lbl in (self.left_label, self.right_label, self.fps_label):
            lbl.setStyleSheet('font-size: 16px; color: #fff; background: #23272f; padding: 10px;')
            lbl.setAlignment(Qt.AlignCenter)
            
        # Style eye blink labels
        for lbl in (self.left_eye_label, self.right_eye_label):
            lbl.setStyleSheet('font-size: 14px; color: #0f0; background: #23272f; padding: 6px;')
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
        
        # Create eye blink control checkbox
        self.blink_control = QCheckBox('Enable Eye Blink Control (Left Eye = Left Click, Right Eye = Right Click)', self)
        self.blink_control.setStyleSheet('color: #fff; font-size: 12px; padding: 5px;')
        self.blink_control.setChecked(False)
        self.sens_slider.valueChanged.connect(self.update_sens_label)
        
        # Create layouts
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.left_label)
        main_layout.addWidget(self.right_label)
        main_layout.addWidget(self.fps_label)
        main_layout.addWidget(self.profile_label)
        main_layout.addWidget(self.sens_label)
        main_layout.addWidget(self.left_eye_label)
        main_layout.addWidget(self.right_eye_label)
        
        # Sensitivity slider layout
        sens_layout = QHBoxLayout()
        sens_layout.addWidget(QLabel('1x', self))
        sens_layout.addWidget(self.sens_slider)
        sens_layout.addWidget(QLabel('10x', self))
        main_layout.addLayout(sens_layout)
        main_layout.addWidget(self.blink_control)
        
        self.setLayout(main_layout)
        self.setStyleSheet('background: #23272f;')
        
    def set_profile(self, profile_name):
        """Update the displayed profile name"""
        self.profile_label.setText(f'Profile: {profile_name}')
        for lbl in (self.left_label, self.right_label, self.fps_label):
            lbl.setStyleSheet('font-size: 16px; color: #fff; background: #23272f; padding: 10px;')
            lbl.setAlignment(Qt.AlignCenter)
        self.fps_label.setStyleSheet('font-size: 14px; color: #0f0; background: #23272f; padding: 6px;')
        self.sens_label = QLabel('Sensitivity: 1.0x', self)
        self.sens_label.setStyleSheet('font-size: 13px; color: #aaa; background: #23272f; padding: 4px;')
        self.sens_label.setAlignment(Qt.AlignCenter)
        self.sens_slider = QSlider(Qt.Horizontal)
        self.sens_slider.setMinimum(10)
        self.sens_slider.setMaximum(100)
        self.sens_slider.setValue(10)
        self.sens_slider.setTickInterval(10)
        self.sens_slider.setSingleStep(1)
        self.sens_slider.setStyleSheet('background: #23272f;')
        self.sens_slider.valueChanged.connect(self.update_sens_label)
        sens_layout = QHBoxLayout()
        sens_layout.addWidget(QLabel('1x', self))
        sens_layout.addWidget(self.sens_slider)
        sens_layout.addWidget(QLabel('10x', self))
        layout = QVBoxLayout()
        layout.addWidget(self.left_label)
        layout.addWidget(self.right_label)
        layout.addWidget(self.fps_label)
        layout.addWidget(self.profile_label)
        layout.addWidget(self.sens_label)
        layout.addLayout(sens_layout)
        self.setLayout(layout)
        self.setStyleSheet('background: #23272f;')
        
    def set_profile(self, profile_name):
        """Update the displayed profile name"""
        self.profile_label.setText(f'Profile: {profile_name}')
    def closeEvent(self, event: QCloseEvent):
        event.ignore()
        self.hide()
    def set_gestures(self, left, right):
        self.left_label.setText(f'Left Hand: {left}')
        self.right_label.setText(f'Right Hand: {right}')
    
    def set_fps(self, fps):
        self.fps_label.setText(f'FPS: {fps:.1f}')
    def update_sens_label(self):
        val = self.sens_slider.value() / 10.0
        self.sens_label.setText(f'Sensitivity: {val:.1f}x')
        
    def set_eye_status(self, left_closed, right_closed, left_clicked, right_clicked):
        """Update the eye status labels with blink and click information"""
        self.left_eye_label.setText(f'Left Eye: {"Closed (Click!)" if left_clicked else "Closed" if left_closed else "Open"}')
        self.right_eye_label.setText(f'Right Eye: {"Closed (Click!)" if right_clicked else "Closed" if right_closed else "Open"}')
        
        # Change color based on state
        self.left_eye_label.setStyleSheet(f'font-size: 14px; color: {"#ff0" if left_clicked else "#f00" if left_closed else "#0f0"}; background: #23272f; padding: 6px;')
        self.right_eye_label.setStyleSheet(f'font-size: 14px; color: {"#ff0" if right_clicked else "#f00" if right_closed else "#0f0"}; background: #23272f; padding: 6px;')
        
    def get_sensitivity(self):
        return self.sens_slider.value() / 10.0

class GestureController:
    def __init__(self, profile_name='metalstorm'):
        self.debug_window = GestureDebugWindow()
        self.debug_window.show()
        self.left_pressed = set()
        self.right_pressed = set()
        self.last_left = 'None'
        self.last_right = 'None'
        
        # Eye blink tracking
        self.left_eye_closed = False
        self.right_eye_closed = False
        self.last_blink_time = {'left': 0, 'right': 0}
        self.blink_cooldown = 0.3  # Seconds between blinks
        # Load the specified game profile
        self.load_profile(profile_name)
        # Listen for F2 to toggle debug window
        self.toggle_thread = threading.Thread(target=self.toggle_debug_listener, daemon=True)
        self.toggle_thread.start()
        
    def load_profile(self, profile_name):
        """Load a game profile and update the gesture mappings."""
        global GESTURE_ACTIONS
        profile = game_gestures.get_profile(profile_name)
        if profile:
            GESTURE_ACTIONS = profile.gesture_map
            print(f'Loaded profile: {profile.name} - {profile.description}')
        self.running = True
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()
        # For smooth cursor movement
        self.smooth_x = pyautogui.size().width // 2
        self.smooth_y = pyautogui.size().height // 2
        self.smooth_factor = 0.77 # 0 < factor <= 1
        
        # Performance optimizations
        self.frame_skip = 2  # Process every 2nd frame
        self.frame_count = 0
        self.fps_counter = deque(maxlen=30)  # Track FPS over 30 frames
        self.last_fps_time = time.time()
        
        # Gesture caching and debouncing
        self.gesture_cache = {'left': None, 'right': None}
        self.last_action_time = {'left': 0, 'right': 0}
        self.debounce_delay = 0.1  # 100ms debounce
        
        # Landmark smoothing buffers
        self.landmark_buffer = {'left': deque(maxlen=3), 'right': deque(maxlen=3)}
        self.face_buffer = deque(maxlen=3)

    def toggle_debug_listener(self):
        while self.running:
            keyboard.wait('f2')
            if self.debug_window.isVisible():
                self.debug_window.hide()
            else:
                self.debug_window.show()
            # Prevent rapid toggling
            while keyboard.is_pressed('f2'):
                pass

    def smooth_landmarks(self, landmarks, hand_type):
        """Apply temporal smoothing to landmarks to reduce jitter"""
        if landmarks is None:
            return None
        
        self.landmark_buffer[hand_type].append(landmarks)
        if len(self.landmark_buffer[hand_type]) < 2:
            return landmarks
        
        # Average recent landmarks for smoothing
        return landmarks  # Simplified - could implement weighted averaging
    
    def update_fps(self):
        """Calculate and update FPS display"""
        current_time = time.time()
        self.fps_counter.append(current_time)
        
        if len(self.fps_counter) > 1:
            fps = len(self.fps_counter) / (current_time - self.fps_counter[0])
            if current_time - self.last_fps_time > 0.5:  # Update FPS display every 0.5s
                self.debug_window.set_fps(fps)
                self.last_fps_time = current_time
    
    def should_process_gesture(self, gesture, hand_type):
        """Check if gesture should be processed (debouncing)"""
        current_time = time.time()
        if (current_time - self.last_action_time[hand_type]) < self.debounce_delay:
            return False
        
        # Cache check - avoid reprocessing same gesture
        if self.gesture_cache[hand_type] == gesture:
            return False
            
        self.gesture_cache[hand_type] = gesture
        self.last_action_time[hand_type] = current_time
        return True
        
    def detect_eye_blink(self, face_landmarks):
        """Detect if eyes are closed using facial landmarks"""
        if not face_landmarks:
            return False, False
            
        # MediaPipe face mesh indices for eyes
        LEFT_EYE = [362, 385, 387, 263, 373, 380]  # Upper and lower eyelid points
        RIGHT_EYE = [33, 160, 158, 133, 153, 144]  # Upper and lower eyelid points
        
        def eye_aspect_ratio(eye_points):
            # Calculate the eye aspect ratio to determine if eye is closed
            points = [face_landmarks.landmark[i] for i in eye_points]
            vertical_dist1 = np.linalg.norm(np.array([points[1].x, points[1].y]) - np.array([points[5].x, points[5].y]))
            vertical_dist2 = np.linalg.norm(np.array([points[2].x, points[2].y]) - np.array([points[4].x, points[4].y]))
            horizontal_dist = np.linalg.norm(np.array([points[0].x, points[0].y]) - np.array([points[3].x, points[3].y]))
            ear = (vertical_dist1 + vertical_dist2) / (2.0 * horizontal_dist)
            return ear
            
        # Calculate eye aspect ratios
        left_ear = eye_aspect_ratio(LEFT_EYE)
        right_ear = eye_aspect_ratio(RIGHT_EYE)
        
        # Threshold for determining if eye is closed
        EYE_AR_THRESH = 0.2
        
        return left_ear < EYE_AR_THRESH, right_ear < EYE_AR_THRESH

    def run(self):
        mp_hands = mp.solutions.hands
        mp_face = mp.solutions.face_mesh
        # Optimized MediaPipe settings
        hands = mp_hands.Hands(
            max_num_hands=2, 
            min_detection_confidence=0.5,  # Lowered from 0.7
            min_tracking_confidence=0.5,   # Lowered from 0.7
            model_complexity=0              # Use lighter model
        )
        face_mesh = mp_face.FaceMesh(
            static_image_mode=False, 
            max_num_faces=1, 
            min_detection_confidence=0.5,   # Lowered from 0.7
            min_tracking_confidence=0.5,    # Lowered from 0.7
            refine_landmarks=False           # Disable refinement for speed
        )
        cap = cv2.VideoCapture(0)
        # Optimize camera settings
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)   # Reduce resolution
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        # Make preview full screen
        cv2.namedWindow('Metalstorm Gesture Control (Webcam Preview)', cv2.WND_PROP_FULLSCREEN)
        cv2.setWindowProperty('Metalstorm Gesture Control (Webcam Preview)', cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        screen_w, screen_h = pyautogui.size()
        # Listen for Escape key in a separate thread
        def esc_listener():
            keyboard.wait('esc')
            self.running = False
        esc_thread = threading.Thread(target=esc_listener, daemon=True)
        esc_thread.start()
        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
            
            self.frame_count += 1
            self.update_fps()
            
            frame = cv2.flip(frame, 1)
            
            # Frame skipping optimization - process every nth frame
            process_frame = (self.frame_count % self.frame_skip) == 0
            
            if process_frame:
                # Resize frame for faster processing
                small_frame = cv2.resize(frame, (320, 240))
                rgb = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                result = hands.process(rgb)
                face_result = face_mesh.process(rgb)
            else:
                # Skip processing, use cached results
                result = None
                face_result = None
            left_gesture = 'None'
            right_gesture = 'None'
            left_hand = None
            right_hand = None
            
            # Only process gestures on processing frames
            if process_frame and result and result.multi_hand_landmarks and result.multi_handedness:
                for i, handness in enumerate(result.multi_handedness):
                    label = handness.classification[0].label
                    landmarks = result.multi_hand_landmarks[i]
                    
                    # Scale landmarks back to original frame size
                    for landmark in landmarks.landmark:
                        landmark.x *= (frame.shape[1] / 320)
                        landmark.y *= (frame.shape[0] / 240)
                    
                    if label == 'Left':
                        left_hand = self.smooth_landmarks(landmarks, 'left')
                    else:
                        right_hand = self.smooth_landmarks(landmarks, 'right')
                        
                left_gesture = classify_gesture(left_hand)
                right_gesture = classify_gesture(right_hand)
            else:
                # Use cached gestures when skipping frames
                left_gesture = self.gesture_cache.get('left', 'None')
                right_gesture = self.gesture_cache.get('right', 'None')
            # Update debug window
            if self.debug_window.isVisible():
                self.debug_window.set_gestures(left_gesture, right_gesture)
            # Handle left hand with debouncing
            left_action = GESTURE_ACTIONS.get(left_gesture, None)
            if left_gesture != self.last_left and self.should_process_gesture(left_gesture, 'left'):
                release_action(GESTURE_ACTIONS.get(self.last_left, None), self.left_pressed)
                send_action(left_action, self.left_pressed, 'left')
                self.last_left = left_gesture
            
            # Handle right hand with debouncing
            right_action = GESTURE_ACTIONS.get(right_gesture, None)
            if right_gesture != self.last_right and self.should_process_gesture(right_gesture, 'right'):
                release_action(GESTURE_ACTIONS.get(self.last_right, None), self.right_pressed)
                send_action(right_action, self.right_pressed, 'right')
                self.last_right = right_gesture
            # Handle face tracking and eye blinks
            if face_result and face_result.multi_face_landmarks:
                face_landmarks = face_result.multi_face_landmarks[0]
                # Nose tip is landmark 1
                nose = face_landmarks.landmark[1]
                x = int(nose.x * screen_w)
                y = int(nose.y * screen_h)
                
                # Handle eye blinks if enabled
                if self.debug_window.blink_control.isChecked():
                    left_closed, right_closed = self.detect_eye_blink(face_landmarks)
                    current_time = time.time()
                    
                    # Handle left eye blink
                    left_clicked = False
                    if left_closed != self.left_eye_closed:
                        if left_closed and current_time - self.last_blink_time['left'] > self.blink_cooldown:
                            pyautogui.mouseDown(button='left')
                            self.last_blink_time['left'] = current_time
                            left_clicked = True
                        elif not left_closed:
                            pyautogui.mouseUp(button='left')
                        self.left_eye_closed = left_closed
                    
                    # Handle right eye blink
                    right_clicked = False
                    if right_closed != self.right_eye_closed:
                        if right_closed and current_time - self.last_blink_time['right'] > self.blink_cooldown:
                            pyautogui.mouseDown(button='right')
                            self.last_blink_time['right'] = current_time
                            right_clicked = True
                        elif not right_closed:
                            pyautogui.mouseUp(button='right')
                        self.right_eye_closed = right_closed
                        
                    # Update eye status display
                    self.debug_window.set_eye_status(left_closed, right_closed, left_clicked, right_clicked)
                # Apply sensitivity multiplier first
                sens = self.debug_window.get_sensitivity()
                # print(sens)
                center_x = screen_w // 2
                center_y = screen_h // 2
                # Calculate movement from center with sensitivity
                dx = int((x - center_x) * sens)
                dy = int((y - center_y) * sens)
                print(sens, dx, dy)
                # Apply smoothing to the final cursor position
                target_x = center_x + dx
                target_y = center_y + dy
                self.smooth_x = int(self.smooth_x + self.smooth_factor * (target_x - self.smooth_x))
                self.smooth_y = int(self.smooth_y + self.smooth_factor * (target_y - self.smooth_y))
                move_mouse_raw(self.smooth_x, self.smooth_y)
                # Draw nose tip
                cv2.circle(frame, (x, y), 10, (0, 255, 255), -1)
            # Show webcam preview with hand and face landmarks (only on processing frames)
            if process_frame:
                if left_hand:
                    mp.solutions.drawing_utils.draw_landmarks(frame, left_hand, mp_hands.HAND_CONNECTIONS)
                if right_hand:
                    mp.solutions.drawing_utils.draw_landmarks(frame, right_hand, mp_hands.HAND_CONNECTIONS)
                if face_result and face_result.multi_face_landmarks:
                    for face_landmarks in face_result.multi_face_landmarks:
                        # Draw only essential face landmarks for performance
                        mp.solutions.drawing_utils.draw_landmarks(
                            frame, face_landmarks, 
                            connections=None,  # Skip connections for speed
                            landmark_drawing_spec=mp.solutions.drawing_utils.DrawingSpec(
                                color=(0,255,0), thickness=1, circle_radius=1
                            )
                        )
            cv2.imshow('Metalstorm Gesture Control (Webcam Preview)', frame)
            if cv2.getWindowProperty('Metalstorm Gesture Control (Webcam Preview)', cv2.WND_PROP_VISIBLE) < 1:
                break
            if cv2.waitKey(1) & 0xFF == 27:
                break
        cap.release()
        cv2.destroyAllWindows()
        self.debug_window.close()
        self.running = False

if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    # Get profile from command line or use launcher
    if len(sys.argv) > 1:
        profile_name = sys.argv[1]
        controller = GestureController(profile_name)
    else:
        # If no profile specified, launch the profile selector
        import gesture_control_launcher
        sys.exit(gesture_control_launcher.main())
    
    sys.exit(app.exec_()) 