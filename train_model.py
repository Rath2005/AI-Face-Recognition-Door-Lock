"""
AI Face Recognition Door Lock System
Model Training Module (train_model.py)

Reads face images from the dataset folder, generates integer labels for each user,
trains an LBPH Face Recognizer, and saves the model (trainer.yml) and labels (labels.json).
"""

import os
import sys
import json
import time
from pathlib import Path
import cv2
import numpy as np
import config

def train_recognizer():
    """Reads dataset, trains LBPH model, and saves trainer.yml and labels.json."""
    print("=" * 60)
    print("       AI FACE RECOGNITION - MODEL TRAINING")
    print("=" * 60)

    # 1. Verify Dataset Directory
    if not os.path.exists(config.DATASET_DIR):
        print(f"[ERROR] Dataset directory not found at: {config.DATASET_DIR}")
        print("[!] Please run 'python capture_faces.py' first to capture face samples.")
        return False

    # Get all subdirectories (each corresponds to a registered user)
    user_folders = [
        f for f in os.listdir(config.DATASET_DIR)
        if (config.DATASET_DIR / f).is_dir() and not f.startswith(".")
    ]

    if not user_folders:
        print("[ERROR] No user folders found in dataset/!")
        print("[!] Please run 'python capture_faces.py' first to capture face samples.")
        return False

    print(f"[*] Found {len(user_folders)} registered user folder(s): {', '.join(user_folders)}")

    faces = []
    labels = []
    label_map = {}  # {numeric_id: user_name}
    current_id = 1

    valid_extensions = ('.jpg', '.jpeg', '.png', '.bmp')

    # 2. Load and Prepare Face Images
    print("\n[*] Loading and preprocessing face images...")

    for folder_name in sorted(user_folders):
        folder_path = config.DATASET_DIR / folder_name
        image_files = [
            f for f in os.listdir(folder_path)
            if f.lower().endswith(valid_extensions)
        ]

        if not image_files:
            print(f"[WARNING] Skipping empty folder: '{folder_name}' (No valid images found).")
            continue

        label_map[current_id] = folder_name
        loaded_count = 0

        for img_name in image_files:
            img_path = folder_path / img_name
            # Read in grayscale mode
            image = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)

            if image is None:
                print(f"[WARNING] Could not read image: {img_path}")
                continue

            # Ensure image matches standardized face size
            if image.shape != (config.FACE_SIZE[1], config.FACE_SIZE[0]):
                image = cv2.resize(image, config.FACE_SIZE, interpolation=cv2.INTER_AREA)

            faces.append(image)
            labels.append(current_id)
            loaded_count += 1

        print(f"    [+] Loaded {loaded_count} images for User '{folder_name}' (Assigned ID: {current_id})")
        current_id += 1

    if not faces:
        print("\n[ERROR] No valid face images could be loaded. Training aborted.")
        return False

    print(f"\n[*] Total samples gathered: {len(faces)} images across {len(label_map)} user(s).")

    # 3. Initialize LBPH Face Recognizer
    print("[*] Initializing LBPH (Local Binary Patterns Histograms) Face Recognizer...")
    try:
        recognizer = cv2.face.LBPHFaceRecognizer_create()
    except AttributeError:
        print("[ERROR] 'cv2.face' is not available. Please verify 'opencv-contrib-python' is installed.")
        return False

    # 4. Train Model
    start_time = time.time()
    print("[*] Training the recognizer, please wait...")
    recognizer.train(faces, np.array(labels, dtype=np.int32))
    elapsed_time = round(time.time() - start_time, 2)
    print(f"[+] Model training completed successfully in {elapsed_time}s!")

    # 5. Save Model and Label Mapping
    os.makedirs(config.TRAINER_DIR, exist_ok=True)

    print(f"[*] Saving model file to: {config.MODEL_PATH}")
    recognizer.write(str(config.MODEL_PATH))

    print(f"[*] Saving user labels to: {config.LABELS_PATH}")
    # Convert integer keys to string for JSON serialization
    json_label_map = {str(k): v for k, v in label_map.items()}
    with open(config.LABELS_PATH, "w", encoding="utf-8") as f:
        json.dump(json_label_map, f, indent=4)

    print("\n" + "=" * 60)
    print(" TRAINING SUMMARY:")
    print(f" - Model file: {config.MODEL_PATH}")
    print(f" - Labels file: {config.LABELS_PATH}")
    print(f" - Users trained: {len(label_map)}")
    for uid, name in label_map.items():
        print(f"     ID {uid} -> {name}")
    print("\n Next Step: Flash 'esp32_door_lock.ino' to ESP32, then run 'python face_recognition.py'!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = train_recognizer()
    sys.exit(0 if success else 1)

