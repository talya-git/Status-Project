# config.py
# ערוך את הפרטים כאן לפני הרצת הסקריפט

PROPERTY = {
    "price":         "₪2,850,000",
    "rooms":         "4 חדרים",
    "floor":         "קומה 5",
    "neighborhood":  "רמת אביב, תל אביב",
    "size":          "120 מ\"ר",
    "agent_name":    "ישראל ישראלי",
    "agent_phone":   "050-0000000",
    "agency_name":   "נדל\"ן פרמיום",
}

# נתיבים
ASSETS_DIR   = "assets"
LOGO_PATH    = "assets/logo.png"
OUTPUT_PATH  = "output/status.mp4"

# ---- פרמטרי Ken Burns לכל תמונה ----
# zoom_from/to: 1.0=ללא זום  |  pan_x/y: פיקסלים לכיוון החלון/קומה
KEN_BURNS_PARAMS = [
    {"zoom_from": 1.0, "zoom_to": 1.35, "pan_x":    0, "pan_y":   0},
    {"zoom_from": 1.2, "zoom_to": 1.55, "pan_x": -110, "pan_y": -90},
    {"zoom_from": 1.0, "zoom_to": 1.28, "pan_x":   55, "pan_y":   0},
    {"zoom_from": 1.1, "zoom_to": 1.0,  "pan_x":    0, "pan_y":  35},
]

# ---- רצף סצנות ----
# type: "drone" | "exterior" | "interior" | "floorplan" | "render"
# effect: "ken_burns" | "floorplan_reveal" | "zoom_through_window" | "split_screen"
# pair: (רק ל-floorplan_reveal ו-split_screen) נתיב לקובץ השני
SCENE_SEQUENCE = [
    {"type": "drone",     "effect": "ken_burns",            "file": "01_drone.mp4"},
    {"type": "exterior",  "effect": "zoom_through_window",  "file": "02_exterior.jpg",
     "window_x": 0.55, "window_y": 0.38},                  # מיקום יחסי של החלון (0-1)
    {"type": "interior",  "effect": "ken_burns",            "file": "03_living.jpg"},
    {"type": "floorplan", "effect": "floorplan_reveal",     "file": "04_floorplan.jpg",
     "pair": "05_render.jpg"},
    {"type": "interior",  "effect": "ken_burns",            "file": "05_render.jpg"},
    {"type": "interior",  "effect": "split_screen",         "file": "06_kitchen.jpg",
     "pair": "07_bedroom.jpg"},
]

# ---- הגדרות וידאו ----
VIDEO_WIDTH        = 1080
VIDEO_HEIGHT       = 1920
FPS                = 30
IMAGE_DURATION     = 4.5    # שניות לכל תמונה
TRANSITION_DURATION = 0.7   # שניות למעבר

# ---- עיצוב ----
PRIMARY_COLOR      = (212, 175, 55)   # זהב
ACCENT_COLOR       = (255, 255, 255)  # לבן
BG_OVERLAY_ALPHA   = 0.55
FONT_PATH          = None             # None = ברירת מחדל, או נתיב ל-.ttf

# ---- אפקטים מתקדמים ----
FLOORPLAN_REVEAL_DURATION = 3.5   # שניות לאנימציית תוכנית→הדמיה
SPLIT_SCREEN_GAP           = 6    # פיקסלים בין שני הפאנלים
DATA_POP_ITEMS = [                # נתונים שקופצים על המסך
    {"label": "מחיר",    "value": "₪2,850,000", "t": 1.5},
    {"label": "חדרים",   "value": "4",           "t": 2.2},
    {"label": "שטח",     "value": "120 מ\"ר",    "t": 2.9},
    {"label": "קומה",    "value": "5",           "t": 3.6},
]
