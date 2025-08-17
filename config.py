import os
from dotenv import load_dotenv
load_dotenv()

# Home Assistant
HA_URL   = os.getenv("HA_URL", "http://homeassistant.local:8123").rstrip("/")
HA_TOKEN = os.getenv("HA_TOKEN", "")

# Voice
GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY", "")
VOICE_MIC_INDEX = os.getenv("VOICE_MIC_INDEX")
MIC_INDEX = int(VOICE_MIC_INDEX) if VOICE_MIC_INDEX and VOICE_MIC_INDEX.isdigit() else None
LANG = "en-US"

# Features
EYES_ENABLED   = os.getenv("EYES_ENABLED", "1") == "1"
TRACK_ENABLED  = os.getenv("TRACK_ENABLED", "1") == "1"

# Camera / tracking
FRONTAL_CASCADE = "haarcascade_frontalface_alt2.xml"
PROFILE_CASCADE = "haarcascade_profileface.xml"
CAM_SIZE = (640, 480)

# Servos (SG90)
I2C_ADDR = 0x40
PULSE_MIN_US = 500
PULSE_MAX_US = 2500
ACTUATION_RANGE = 180
PAN_CH  = 0
TILT_CH = 1  # if unused, pass None in main
PAN_MIN, PAN_MAX, PAN_CENTER = 5, 175, 90

# TFT pins and constants
TFT_WIDTH, TFT_HEIGHT = 128, 160
TFT_DC  = "GPIO24"
TFT_RST = "GPIO25"
TFT_BL  = "GPIO22"
