"""
AI Face Recognition Door Lock System
Live Face Recognition & ESP32 Controller (face_recognition.py)

Captures live webcam stream, identifies faces using trained LBPH model,
displays real-time status overlay, and communicates with ESP32 over Serial
to unlock the door for authorized users or trigger buzzer warnings for unknown individuals.
"""

import os
import sys
import time
import json
import cv2
import serial
import serial.tools.list_ports
import config

class ESP32Controller:
    """Manages Serial communication with the ESP32 microcontroller."""

    def __init__(self, port: str, baud_rate: int, timeout: float = 1.0):
        self.port = port
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.serial_conn = None
        self.is_connected = False
        self.connect()

    def connect(self):
        """Attempts connection to the specified COM port."""
        print(f"\n[*] Connecting to ESP32 on port {self.port} at {self.baud_rate} baud...")
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=self.timeout
            )
            # Allow ESP32 a moment to auto-reset after serial connection
            time.sleep(2.0)
            self.is_connected = True
            print(f"[+] Successfully connected to ESP32 on {self.port}!")
        except (serial.SerialException, FileNotFoundError, PermissionError) as err:
            self.is_connected = False
            self.serial_conn = None
            print(f"[!] Warning: Could not connect to ESP32 on {self.port}: {err}")
            self._print_available_ports()
            print("[*] Running in SIMULATION / OFFLINE mode (Face recognition active, serial disabled).\n")

    def _print_available_ports(self):
        """Helper to list available COM ports on the system."""
        ports = list(serial.tools.list_ports.comports())
        if ports:
            print("[*] Available COM ports detected on your PC:")
            for p in ports:
                print(f"    - {p.device}: {p.description}")
            print(f"[TIP] Update 'SERIAL_PORT = \"<PORT>\"' in config.py with your ESP32's COM port.")
        else:
            print("[!] No active COM ports found. Ensure your ESP32 USB cable is securely connected.")

    def send_command(self, command: str) -> bool:
        """Sends a newline-terminated string command to ESP32."""
        if not self.is_connected or self.serial_conn is None:
            # Print simulation message so the user can verify behavior without hardware
            print(f"[SIMULATION] ESP32 would receive command: '{command}'")
            return False

        try:
            formatted_cmd = f"{command.strip()}\n"
            self.serial_conn.write(formatted_cmd.encode('utf-8'))
            self.serial_conn.flush()
            print(f"[SERIAL -> ESP32] Sent: '{command}'")
            return True
        except serial.SerialException as err:
            print(f"[ERROR] Failed to send serial command: {err}")
            self.is_connected = False
            return False

    def close(self):
        """Closes the serial connection safely."""
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.close()
                print("[*] ESP32 Serial connection closed safely.")
            except Exception:
                pass


def load_model_and_labels():
    """Loads trained LBPH model and user label dictionary."""
    if not os.path.exists(config.MODEL_PATH):
        print(f"[ERROR] Model file not found at: {config.MODEL_PATH}")
        print("[!] Please run 'python capture_faces.py' followed by 'python train_model.py' first.")
        return None, None

    if not os.path.exists(config.LABELS_PATH):
        print(f"[ERROR] Labels mapping not found at: {config.LABELS_PATH}")
        return None, None

    print("[*] Loading trained LBPH face recognizer...")
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(str(config.MODEL_PATH))

    print("[*] Loading user labels...")
    with open(config.LABELS_PATH, "r", encoding="utf-8") as f:
        json_labels = json.load(f)

    # Convert string keys back to integer IDs
    labels_map = {int(k): v for k, v in json_labels.items()}
    print(f"[+] Loaded {len(labels_map)} registered user(s): {list(labels_map.values())}")
    return recognizer, labels_map


def run_face_recognition():
    """Main recognition loop with live video and ESP32 trigger."""
    print("=" * 60)
    print("      AI FACE RECOGNITION - LIVE DOOR LOCK CONTROLLER")
    print("=" * 60)

    # 1. Load Model & Labels
    recognizer, labels_map = load_model_and_labels()
    if recognizer is None or labels_map is None:
        return

    # 2. Load Haar Cascade Face Detector
    if not os.path.exists(config.CASCADE_PATH):
        print(f"[ERROR] Haar cascade file missing at: {config.CASCADE_PATH}")
        return

    face_cascade = cv2.CascadeClassifier(config.CASCADE_PATH)
    if face_cascade.empty():
        print(f"[ERROR] Failed to load cascade classifier from {config.CASCADE_PATH}")
        return

    # 3. Connect to ESP32
    esp32 = ESP32Controller(config.SERIAL_PORT, config.BAUD_RATE, config.SERIAL_TIMEOUT)

    # 4. Open Webcam
    print(f"[*] Starting webcam (Index {config.CAMERA_INDEX})...")
    cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"[ERROR] Failed to open webcam index {config.CAMERA_INDEX}.")
        print("[!] Ensure no other application (Zoom, Teams, Camera app) is using your webcam.")
        esp32.close()
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    # State tracking variables
    last_unlock_time = 0.0
    last_unknown_alert_time = 0.0
    is_door_unlocked = False

    window_name = "AI Face Recognition Door Lock - Live Feed"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

    print("\n" + "-" * 60)
    print(" SYSTEM IS READY AND MONITORING.")
    print(" - Authorized user detected -> Sends 'UNLOCK' (Door opens for 5s)")
    print(" - Unknown face detected   -> Displays 'UNKNOWN' & Sounds Buzzer")
    print(" - Press 'Q' to exit cleanly.")
    print("-" * 60 + "\n")

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("[ERROR] Failed to grab frame from webcam.")
                break

            # Mirror image for intuitive viewing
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

            # Update door lock visual state based on 5-second timer
            if is_door_unlocked and (current_time - last_unlock_time >= config.UNLOCK_DURATION):
                is_door_unlocked = False

            detected_any_face = False
            primary_status = "SCANNING..."
            status_color = (200, 200, 200)

            for (x, y, w, h) in faces:
                detected_any_face = True
                face_roi = gray[y:y + h, x:x + w]
                
                # Standardize face size for LBPH recognizer
                resized_roi = cv2.resize(face_roi, config.FACE_SIZE, interpolation=cv2.INTER_AREA)

                # Predict identity and confidence (distance)
                # In LBPH: 0 = perfect match, lower score = closer match.
                label_id, distance = recognizer.predict(resized_roi)

                # Convert distance to approximate percentage match (for human readability)
                # Typically distance ranges from ~35 (very close) to 90+ (poor match)
                match_percentage = max(0, min(100, int(100 - distance)))

                if distance < config.CONFIDENCE_THRESHOLD and label_id in labels_map:
                    # AUTHORIZED USER DETECTED
                    person_name = labels_map[label_id]
                    box_color = (0, 255, 0) # Green
                    tag_text = f"{person_name} ({match_percentage}%)"
                    primary_status = f"AUTHORIZED: {person_name}"
                    status_color = (0, 255, 0)

                    # Trigger UNLOCK if not in cooldown
                    time_since_unlock = current_time - last_unlock_time
                    if time_since_unlock >= config.UNLOCK_COOLDOWN:
                        print(f"\n[EVENT] Authorized face '{person_name}' recognized! (Distance: {distance:.1f})")
                        esp32.send_command("UNLOCK")
                        last_unlock_time = current_time
                        is_door_unlocked = True

                else:
                    # UNKNOWN PERSON DETECTED
                    box_color = (0, 0, 255) # Red
                    tag_text = "UNKNOWN PERSON"
                    primary_status = "ACCESS DENIED: UNKNOWN"
                    status_color = (0, 0, 255)

                    # Trigger buzzer warning if cooldown elapsed and door is locked
                    time_since_alert = current_time - last_unknown_alert_time
                    if not is_door_unlocked and (time_since_alert >= config.UNKNOWN_WARNING_COOLDOWN):
                        print(f"\n[SECURITY] Unknown face detected (Distance: {distance:.1f} >= {config.CONFIDENCE_THRESHOLD})")
                        esp32.send_command("UNKNOWN")
                        last_unknown_alert_time = current_time

                # Draw bounding box and label tag around face
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), box_color, 2)
                cv2.rectangle(display_frame, (x, y - 30), (x + w, y), box_color, -1)
                cv2.putText(
                    display_frame,
                    tag_text,
                    (x + 6, y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    2
                )
                break  # Process primary face to maintain high FPS

            # ==========================================
            # UI OVERLAY GRAPHICS
            # ==========================================
            # Top Banner (Project Title & System Status)
            cv2.rectangle(display_frame, (0, 0), (config.FRAME_WIDTH, 70), (25, 25, 25), -1)

            cv2.putText(
                display_frame,
                "AI Face Recognition Door Lock",
                (15, 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            # Hardware connection status badge
            hw_status_text = f"ESP32: {config.SERIAL_PORT}" if esp32.is_connected else "ESP32: OFFLINE"
            hw_badge_color = (0, 200, 0) if esp32.is_connected else (0, 140, 255)
            cv2.putText(
                display_frame,
                hw_status_text,
                (config.FRAME_WIDTH - 170, 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                hw_badge_color,
                1
            )

            # Recognition status line
            cv2.putText(
                display_frame,
                f"Status: {primary_status}",
                (15, 52),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                status_color,
                2
            )

            # Door Lock Badge (LOCKED / UNLOCKED)
            if is_door_unlocked:
                remaining_sec = max(0.0, round(config.UNLOCK_DURATION - (current_time - last_unlock_time), 1))
                door_badge = f"DOOR: UNLOCKED ({remaining_sec}s)"
                door_color = (0, 255, 0)
            else:
                door_badge = "DOOR: LOCKED"
                door_color = (0, 0, 255)

            cv2.putText(
                display_frame,
                door_badge,
                (config.FRAME_WIDTH - 210, 52),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                door_color,
                2
            )

            # Bottom info bar
            cv2.rectangle(display_frame, (0, config.FRAME_HEIGHT - 30), (config.FRAME_WIDTH, config.FRAME_HEIGHT), (25, 25, 25), -1)
            cv2.putText(
                display_frame,
                "Controls: Press 'Q' to quit",
                (15, config.FRAME_HEIGHT - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (180, 180, 180),
                1
            )

            cv2.imshow(window_name, display_frame)

            # Handle user exit key
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                print("\n[*] Exiting face recognition controller...")
                break

    except KeyboardInterrupt:
        print("\n[*] Interrupted by user.")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        esp32.close()
        print("[+] Application terminated cleanly.")

if __name__ == "__main__":
    run_face_recognition()

