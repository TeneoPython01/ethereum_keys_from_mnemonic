# Core display settings
NATIVE_W = 256
NATIVE_H = 224
SCALE = 3
SCREEN_W = NATIVE_W * SCALE   # 768
SCREEN_H = NATIVE_H * SCALE   # 672

FPS = 60
TITLE = "Post-Pandemic Fantasy RPG"
TILE_SIZE = 16

# Player movement speed in native pixels per second
PLAYER_SPEED = 90

# Colours
BLACK   = (0,   0,   0)
WHITE   = (255, 255, 255)
RED     = (220, 50,  50)
GREEN   = (50,  200, 50)
DARK_GREEN = (20, 80, 20)
BLUE    = (50,  100, 220)
YELLOW  = (255, 230, 50)
GREY    = (120, 120, 120)
DARK_GREY = (40, 40,  40)
BROWN   = (139, 90,  43)
TEAL    = (0,   180, 160)
PURPLE  = (140, 60,  200)

# Tile colours (used when image assets are absent)
TILE_WALL_COLOR    = (80,  60,  40)
TILE_FLOOR_COLOR   = (140, 120, 80)
TILE_GRASS_COLOR   = (60,  140, 60)
TILE_TOWN_COLOR    = (180, 160, 80)
TILE_NPC_COLOR     = (200, 100, 50)

# Encounter tuning
ENCOUNTER_STEP_MIN = 80
ENCOUNTER_STEP_MAX = 120
