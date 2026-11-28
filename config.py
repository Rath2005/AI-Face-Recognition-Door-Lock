"""
AI Face Recognition Door Lock System
Configuration File (config.py)

Contains all hardware pins, serial settings, face detection/recognition
hyperparameters, and file system paths.
"""

import os
from pathlib import Path

# ==========================================
# BASE PATHS
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
TRAINER_DIR = BASE_DIR / "trainer"
MODEL_PATH = TRAINER_DIR / "trainer.yml"
LABELS_PATH = TRAINER_DIR / "labels.json"

# Haar Cascade Classifier File
# Check for local project file first, otherwise fall back to cv2 default path
LOCAL_CASCADE = BASE_DIR / "haarcascade_frontalface_default.xml"
if LOCAL_CASCADE.exists():
    CASCADE_PATH = str(LOCAL_CASCADE)
else:
    import cv2
    CASCADE_PATH = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")

# ==========================================
# CAMERA SETTINGS
# ==========================================
CAMERA_INDEX = 0             # 0 is usually the built-in laptop webcam
FRAME_WIDTH = 640            # Webcam feed width
FRAME_HEIGHT = 480           # Webcam feed height

# ==========================================
# FACE DETECTION PARAMETERS (Haar Cascade)
# ==========================================
SCALE_FACTOR = 1.2           # Parameter specifying how much the image size is reduced at each scale
MIN_NEIGHBORS = 5            # Parameter specifying how many neighbors each candidate rectangle should have
MIN_FACE_SIZE = (80, 80)     # Minimum possible face size in pixels

# ==========================================
# DATASET CAPTURE SETTINGS
# ==========================================
CAPTURE_COUNT = 100          # Number of face samples to capture per registered user
FACE_SIZE = (200, 200)       # Standardized size (width, height) to crop and resize faces for training

# ==========================================
# LBPH RECOGNIZER & THRESHOLD
# ==========================================
# LBPH returns a distance/dissimilarity score:
# - A score of 0 is an exact match.
# - Scores below CONFIDENCE_THRESHOLD (typically 60-75) indicate a recognized person.
# - Scores above CONFIDENCE_THRESHOLD indicate an UNKNOWN person.
CONFIDENCE_THRESHOLD = 70.0

# ==========================================
# SERIAL COMMUNICATION (ESP32)
# ==========================================
# Change this COM port to match your ESP32 in Windows Device Manager (e.g., 'COM3', 'COM4')
SERIAL_PORT = "COM10"
BAUD_RATE = 115200
SERIAL_TIMEOUT = 1.0         # Seconds to wait for serial read/write

# ==========================================
# DOOR LOCK & RECOGNITION COOLDOWN (SECONDS)
# ==========================================
UNLOCK_DURATION = 5.0        # Time the door remains unlocked on the ESP32 (seconds)
UNLOCK_COOLDOWN = 7.0        # Cooldown period before Python will send another UNLOCK command
UNKNOWN_WARNING_COOLDOWN = 4.0  # Cooldown between sending UNKNOWN buzzer alert commands

