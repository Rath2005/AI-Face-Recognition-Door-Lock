"""
AI Face Recognition Door Lock System
Face Registration Module (capture_faces.py)

Captures face samples using the laptop webcam, converts them to grayscale,
resizes them, and stores them in the dataset folder for model training.
"""

import os
import sys
import time
import re
import cv2
import config

def sanitize_folder_name(name: str) -> str:
    """Sanitize the input name to create a safe Windows folder name."""
    sanitized = re.sub(r'[<>:"/\\|?*]', '', name).strip()
    return sanitized if sanitized else "user_" + str(int(time.time()))

def capture_user_faces():
    """Main function to register a new user by capturing face images."""
    print("=" * 60)
    print("      AI FACE RECOGNITION - USER REGISTRATION")
    print("=" * 60)

    # 1. Prompt for User Name / ID
    while True:
        user_name = input("\nEnter user name or ID to register (or 'exit' to quit): ").strip()
        if not user_name:
            print("[!] Name cannot be empty. Please enter a valid name.")
            continue
        if user_name.lower() == 'exit':
            print("[*] Registration cancelled by user.")
            return
        break

    safe_name = sanitize_folder_name(user_name)
    user_dataset_dir = config.DATASET_DIR / safe_name
    os.makedirs(user_dataset_dir, exist_ok=True)

    print(f"\n[*] Target directory: {user_dataset_dir}")
    print(f"[*] Target capture count: {config.CAPTURE_COUNT} face samples")
    print("[*] Loading Haar Cascade face detector...")

    # 2. Load Haar Cascade
    if not os.path.exists(config.CASCADE_PATH):
        print(f"[ERROR] Haar cascade file not found at: {config.CASCADE_PATH}")
        print("[!] Please check config.py and ensure the xml file exists.")
        return

    face_cascade = cv2.CascadeClassifier(config.CASCADE_PATH)
    if face_cascade.empty():
        print(f"[ERROR] Failed to load Haar cascade from {config.CASCADE_PATH}")
        return

    # 3. Initialize Webcam
    print(f"[*] Opening webcam (Index {config.CAMERA_INDEX})...")
    cap = cv2.VideoCapture(config.CAMERA_INDEX)

    if not cap.isOpened():
        print(f"[ERROR] Could not open camera with index {config.CAMERA_INDEX}.")
        print("[!] Check if your laptop webcam is in use by another app or check CAMERA_INDEX in config.py.")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    print("\n" + "-" * 60)
    print(" INSTRUCTIONS:")
    print(" - Look straight at the camera.")
    print(" - Turn your head slightly (left, right, up, down) for varied angles.")
    print(" - Keep good lighting on your face.")
    print(" - Press 'q' or 'Q' at any time to abort/close.")
    print("-" * 60 + "\n")

    count = 0
    start_time = time.time()
    last_capture_time = 0.0
    capture_interval = 0.08  # ~12 frames per second max capture rate to allow varied poses

    window_name = f"Face Registration - {safe_name}"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("\n[ERROR] Failed to read frame from webcam.")
                break

            # Mirror view for natural interaction
            frame = cv2.flip(frame, 1)
            display_frame = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Detect faces
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=config.SCALE_FACTOR,
                minNeighbors=config.MIN_NEIGHBORS,
                minSize=config.MIN_FACE_SIZE
            )

            current_time = time.time()

            # Process faces
            for (x, y, w, h) in faces:
                # Draw bounding box on display
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

                # Capture face if interval has passed and target not reached
                if (current_time - last_capture_time >= capture_interval) and (count < config.CAPTURE_COUNT):
                    # Crop face region of interest (ROI)
                    face_roi = gray[y:y + h, x:x + w]
                    
                    # Resize to standard dimensions for LBPH training
                    resized_face = cv2.resize(face_roi, config.FACE_SIZE, interpolation=cv2.INTER_AREA)

                    count += 1
                    file_path = user_dataset_dir / f"face_{count:04d}.jpg"
                    cv2.imwrite(str(file_path), resized_face)
                    last_capture_time = current_time

                # We only track the first detected face per frame
                break

            # Draw UI information overlay on top
            cv2.rectangle(display_frame, (0, 0), (config.FRAME_WIDTH, 75), (30, 30, 30), -1)
            cv2.putText(
                display_frame,
                f"Registering: {safe_name}",
                (15, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )
            
            # Progress bar
            progress_ratio = count / config.CAPTURE_COUNT
            bar_width = 300
            bar_height = 15
            bar_x = 15
            bar_y = 38
            cv2.rectangle(display_frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (100, 100, 100), 1)
            cv2.rectangle(display_frame, (bar_x, bar_y), (bar_x + int(bar_width * progress_ratio), bar_y + bar_height), (0, 255, 0), -1)

            cv2.putText(
                display_frame,
                f"Captured: {count}/{config.CAPTURE_COUNT} ({int(progress_ratio * 100)}%)",
                (bar_x + bar_width + 15, bar_y + 13),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0) if count >= config.CAPTURE_COUNT else (200, 200, 200),
                2
            )

            cv2.putText(
                display_frame,
                "Press 'Q' to Stop",
                (config.FRAME_WIDTH - 150, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 200, 255),
                1
            )

            cv2.imshow(window_name, display_frame)

            # Check if target reached
            if count >= config.CAPTURE_COUNT:
                print(f"\n[+] Successfully captured {count} images for '{safe_name}'!")
                break

            # Check for 'q' key press
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                print(f"\n[*] Capture interrupted by user after {count} images.")
                break

    except KeyboardInterrupt:
        print("\n[*] Interrupted via keyboard.")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    elapsed = round(time.time() - start_time, 1)
    print("=" * 60)
    print(f" Summary: Captured {count} images in {elapsed}s.")
    print(f" Stored in: {user_dataset_dir}")
    print(" Next Step: Run 'python train_model.py' to train the recognition model.")
    print("=" * 60)

if __name__ == "__main__":
    capture_user_faces()

