"""
Game-specific gesture mappings for gesture control system.
Each game profile defines mappings between hand gestures and keyboard/mouse actions.
"""
import os
import json

class GameGestureProfile:
    def __init__(self, name, description, gesture_map):
        self.name = name
        self.description = description
        self.gesture_map = gesture_map

    def get_action(self, gesture):
        """Get the mapped action for a given gesture."""
        return self.gesture_map.get(gesture, None)

# List of available gestures for reference
AVAILABLE_GESTURES = [
    'Open Palm',     # All fingers extended
    'Fist',         # Closed fist
    'Point',        # Index finger pointing
    'Victory',      # Peace sign / V shape
    'Thumb Up',     # Thumbs up gesture
    'OK',           # OK sign (thumb and index touching)
    'Three Fingers', # Three fingers extended
    'Four Fingers', # Four fingers extended
    'None'          # No gesture detected
]

# Example game profiles
GAME_PROFILES = {
    'metalstorm': GameGestureProfile(
        name="Metalstorm",
        description="Default profile for Metalstorm game",
        gesture_map={
            'Open Palm': 'w',            # Accelerate
            'Fist': 's',                # Airbrake
            'Point': 'left',            # Gun (left click)
            'Victory': 'right',         # Missile (right click)
            'Thumb Up': 'f',            # Flares
            'OK': 'q',                  # Weapon Switch
            'Three Fingers': '1',       # Switch 1
            'Four Fingers': '2',        # Switch 2
            'None': None
        }
    ),
    
    'racing_game': GameGestureProfile(
        name="Racing Game",
        description="Generic profile for racing games",
        gesture_map={
            'Open Palm': 'w',           # Accelerate
            'Fist': 's',               # Brake
            'Point': 'a',              # Steer Left
            'Victory': 'd',            # Steer Right
            'Thumb Up': 'space',       # Handbrake
            'OK': 'e',                 # Look Behind
            'Three Fingers': 'shift',  # Gear Up
            'Four Fingers': 'ctrl',    # Gear Down
            'None': None
        }
    ),
    
    'fps_game': GameGestureProfile(
        name="FPS Game",
        description="Generic profile for FPS games",
        gesture_map={
            'Open Palm': 'w',           # Move Forward
            'Fist': 'ctrl',            # Crouch
            'Point': 'left',           # Shoot
            'Victory': 'right',        # Aim Down Sights
            'Thumb Up': 'r',           # Reload
            'OK': 'e',                 # Use/Interact
            'Three Fingers': 'space',  # Jump
            'Four Fingers': 'shift',   # Sprint
            'None': None
        }
    )
}

def get_profile(game_name):
    """Get a game profile by name."""
    return GAME_PROFILES.get(game_name.lower(), None)

def create_custom_profile(name, description, gesture_map):
    """Create a new custom game profile."""
    GAME_PROFILES[name.lower()] = GameGestureProfile(name, description, gesture_map)
    return GAME_PROFILES[name.lower()]

def load_custom_profiles():
    """Load custom profiles from the config directory."""
    config_dir = "config"
    if not os.path.exists(config_dir):
        return
        
    for file in os.listdir(config_dir):
        if file.endswith("_profile.json"):
            try:
                with open(os.path.join(config_dir, file), 'r') as f:
                    profile_data = json.load(f)
                    create_custom_profile(
                        name=profile_data["name"],
                        description=profile_data["description"],
                        gesture_map=profile_data["gesture_map"]
                    )
            except Exception as e:
                print(f"Error loading custom profile {file}: {str(e)}")

def list_profiles():
    """List all available game profiles."""
    # Load any custom profiles first
    load_custom_profiles()
    return list(GAME_PROFILES.keys())

def validate_gesture_map(gesture_map):
    """Validate that a gesture map only uses available gestures."""
    return all(gesture in AVAILABLE_GESTURES for gesture in gesture_map.keys())