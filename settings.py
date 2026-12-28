"""Runtime settings for the Cherry Moon district explorer."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
MAPS_DIR = PROJECT_ROOT / "assets" / "images" / "maps"
COLLISIONS_DIR = MAPS_DIR / "collisions"
FOREGROUND_DIR = MAPS_DIR / "foreground"
INTERIORS_DIR = PROJECT_ROOT / "assets" / "images" / "interiors"
AUDIO_DIR = PROJECT_ROOT / "assets" / "audio"
SAVE_FILE = PROJECT_ROOT / "save_data.json"

MAP_FILES = (
    ("01_moon_shrine.png", "02_sakura_garden.png", "03_dream_district.png"),
    (
        "04_sakura_residence.png",
        "05_sakura_shopping_street.png",
        "06_peach_coast.png",
    ),
)
MAP_LABELS = (
    ("Moon Shrine", "Sakura Garden", "Dream District"),
    ("Sakura Residence", "Shopping Street", "Peach Coast"),
)
START_MAP = (0, 1)

PLAYER_NAME = "Luna"
INTERNAL_WIDTH = 960
INTERNAL_HEIGHT = 540
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60
PLAYER_SPEED = 205.0
PLAYER_SCALE = 1.5
PLAYER_SPAWN = (0.45, 0.35)
CAMERA_FOLLOW_SMOOTHING = 10.0
EXIT_BAND = (0.12, 0.88)
EDGE_MARGIN = 12
COLLISION_RADIUS = 5
DEBUG_MASK_SIZE = (220, 147)

# Nouveaux paramètres optionnels (compatibles avec l'existant)
USE_SAVED_MASKS = True
INTERACT_RADIUS = 58
ENABLE_PETALS = True
PETAL_COUNT = 26
ENABLE_SOUND = True
ENABLE_TRANSITIONS = True
TRANSITION_SPEED = 3.2
LETTERBOX_COLOR = (251, 224, 230)

START_IMAGE = PROJECT_ROOT / "presentation" / "title_screen.png"
