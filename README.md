# AI-Based Face Recognition Door Lock Using ESP32

An intelligent, computer-vision-powered biometric door access control system. The system uses a laptop webcam to capture live video, detects and verifies human faces using OpenCV's Local Binary Patterns Histograms (LBPH) algorithm in Python, and securely controls an SG90 servo motor door lock mechanism via an ESP32 DevKit V1 microcontroller over USB Serial communication.

---

## Table of Contents
1. [Project Introduction](#1-project-introduction)
2. [Project Aim](#2-project-aim)
3. [Working Principle](#3-working-principle)
4. [Complete Component List](#4-complete-component-list)
5. [Hardware Pin Configuration Table](#5-hardware-pin-configuration-table)
6. [Circuit Connection Instructions](#6-circuit-connection-instructions)
7. [Software Requirements](#7-software-requirements)
8. [Python Environment Activation Instructions](#8-python-environment-activation-instructions)
9. [How to Register a New Face](#9-how-to-register-a-new-face)
10. [How to Train the Recognition Model](#10-how-to-train-the-recognition-model)
11. [How to Upload ESP32 Code Through Arduino IDE](#11-how-to-upload-esp32-code-through-arduino-ide)
12. [How to Identify the ESP32 COM Port](#12-how-to-identify-the-esp32-com-port)
13. [How to Run the Complete Project](#13-how-to-run-the-complete-project)
14. [Troubleshooting Common Errors](#14-troubleshooting-common-errors)
15. [Expected Output](#15-expected-output)
16. [Future Improvements](#16-future-improvements)

---

## 1. Project Introduction

Traditional mechanical keys and passcode systems are vulnerable to loss, theft, and unauthorized duplication. Biometric security, particularly facial recognition, provides contactless, secure, and user-friendly access.

This project implements an edge-assisted biometric door lock:
- **Vision Processing & AI Inference:** Handled by a Python application on the laptop using OpenCV Haar Cascades (for face detection) and LBPH (for face recognition).
- **Physical Actuation & Security Feedback:** Handled by an ESP32 microcontroller controlling an SG90 servo motor, status indicator LEDs, and a warning buzzer.
- **Inter-device Protocol:** Deterministic USB Serial communication at 115200 baud.

---

## 2. Project Aim

The objective of this project is to build an end-to-end, real-time AI security door lock system that:
1. Accurately detects and recognizes registered authorized individuals using a standard laptop webcam.
2. Transmits an authorization trigger to the ESP32 to unlock the door when an authorized user is identified.
3. Automatically re-locks the door after a 5-second security interval.
4. Denies access and sounds a buzzer alert if an unknown or unregistered person attempts entry.
5. Provides a clear real-time graphical monitoring interface on screen.

---

## 3. Working Principle

The architecture divides computation and physical actuation into two interconnected tiers:

```
+-------------------------------------------------------------+
|                      LAPTOP / PC                            |
|                                                             |
|  [Webcam] ---> [Haar Cascade Detector] ---> [LBPH Model]   |
|                                                    |        |
|                                                    v        |
|                                             Decision Logic  |
|                                             /            \  |
|                         Authorized Face    /              \ | Unknown Face
|                                           v                v|
|                                    "UNLOCK\n"         "UNKNOWN\n"
+-------------------------------------------|-----------------|
                                            | USB Serial      |
+-------------------------------------------|-----------------|
|                      ESP32 CONTROLLER     v                 v
|                                                             |
|  - "UNLOCK"  ---> Servo 90° | Green LED ON | 5s Timer       |
|                   After 5s  ---> Servo 0°  | Red LED ON     |
|  - "UNKNOWN" ---> Buzzer Beep Alert | Door remains LOCKED   |
+-------------------------------------------------------------+
```

1. **Face Detection:** The webcam captures frames at 640x480 resolution. OpenCV's Haar Feature-based Cascade Classifier scans each frame for human faces.
2. **Feature Extraction & Prediction:** Detected face regions are cropped, converted to 8-bit grayscale, and normalized to 200x200 pixels. The LBPH recognizer computes texture histograms and calculates a distance score against registered users.
3. **Thresholding & Access Decision:**
   - If `distance < CONFIDENCE_THRESHOLD` (default: 70.0), the face is classified as an **Authorized User**.
   - If `distance >= CONFIDENCE_THRESHOLD`, the face is classified as an **Unknown Person**.
4. **Serial Transmission:**
   - On authorized recognition, Python sends `UNLOCK\n`.
   - On unknown detection, Python sends `UNKNOWN\n`.
5. **Actuator Execution on ESP32:**
   - Receiving `UNLOCK`: ESP32 sets Servo to 90°, illuminates Green LED, turns off Red LED, and schedules auto-locking via `millis()` after 5000 ms.
   - Receiving `UNKNOWN`: ESP32 sounds a dual-beep alert on the buzzer, keeping Red LED illuminated and the door locked.

---

## 4. Complete Component List

| # | Component | Quantity | Purpose |
|---|-----------|----------|---------|
| 1 | **ESP32 DevKit V1** (30-pin or 36-pin) | 1 | Microcontroller for servo, LED, and buzzer control |
| 2 | **SG90 9g Micro Servo Motor** | 1 | Physical door locking latch mechanism |
| 3 | **Laptop Webcam** | 1 | Real-time video capture device |
| 4 | **Red LED (5mm)** | 1 | Visual indicator for LOCKED / ACCESS DENIED |
| 5 | **Green LED (5mm)** | 1 | Visual indicator for UNLOCKED / ACCESS GRANTED |
| 6 | **Resistors (220Ω - 330Ω)** | 2 | Current-limiting resistors for LEDs |
| 7 | **Active Buzzer (5V)** | 1 | Acoustic alarm for unknown face detection |
| 8 | **External 5V DC Power Supply** | 1 | Dedicated power for SG90 servo (avoids ESP32 brownouts) |
| 9 | **Breadboard** | 1 | Prototyping circuit layout |
| 10 | **Jumper Wires (M-M, M-F)** | 15+ | Circuit interconnects |
| 11 | **Micro-USB to USB-A Cable** | 1 | Data & power cable connecting ESP32 to laptop |

---

## 5. Hardware Pin Configuration Table

| Component | Pin / Terminal | ESP32 GPIO Pin | Description / Notes |
|-----------|----------------|----------------|---------------------|
| **SG90 Servo** | Signal (Orange/Yellow) | **GPIO 18** | 50Hz PWM signal |
| **SG90 Servo** | VCC (Red) | **External 5V (+)** | Connect to external regulated 5V power supply |
| **SG90 Servo** | GND (Brown/Black) | **GND (Common)** | Connect to external 5V GND & ESP32 GND |
| **Red LED** | Anode (+) via 220Ω resistor | **GPIO 26** | Output: HIGH = Door Locked |
| **Red LED** | Cathode (-) | **GND** | Connect to ESP32 Ground |
| **Green LED** | Anode (+) via 220Ω resistor | **GPIO 25** | Output: HIGH = Door Unlocked |
| **Green LED** | Cathode (-) | **GND** | Connect to ESP32 Ground |
| **Buzzer** | Positive (+) | **GPIO 27** | Output: HIGH = Buzzer Active |
| **Buzzer** | Negative (-) | **GND** | Connect to ESP32 Ground |

> **IMPORTANT POWER NOTE:** Do NOT power the SG90 servo motor from the ESP32 3.3V or Vin pin. Servo motors draw peak currents (up to 500mA-1A under stall) that will cause ESP32 voltage dips and brownout crashes. Use an external 5V power adapter (or a 5V breadboard power module) and **tie all grounds (ESP32 GND, Servo GND, and Power Supply GND) together**.

---

## 6. Circuit Connection Instructions

1. **Common Ground Connection:**
   - Insert a jumper wire from the ESP32 `GND` pin to the negative (-) blue rail on the breadboard.
   - Connect the external 5V power supply ground (-) to the same negative rail.
2. **Servo Motor Connection:**
   - Connect the Servo **Red wire (VCC)** to the external 5V positive (+) rail.
   - Connect the Servo **Brown/Black wire (GND)** to the common negative (-) ground rail.
   - Connect the Servo **Orange/Yellow wire (Signal)** directly to ESP32 **GPIO 18**.
3. **LED Indicators:**
   - Place the Red LED on the breadboard. Connect its long leg (Anode) through a 220Ω resistor to ESP32 **GPIO 26**. Connect its short leg (Cathode) to the ground rail.
   - Place the Green LED on the breadboard. Connect its long leg (Anode) through a 220Ω resistor to ESP32 **GPIO 25**. Connect its short leg (Cathode) to the ground rail.
4. **Buzzer:**
   - Connect the Buzzer positive (+) pin to ESP32 **GPIO 27**.
   - Connect the Buzzer negative (-) pin to the common ground rail.
5. **USB Cable:**
   - Connect the ESP32 DevKit to your laptop using a high-quality data-capable Micro-USB cable.

---

## 7. Software Requirements

- **Operating System:** Windows 10 / 11 (64-bit)
- **Python:** Python 3.12 (inside preconfigured `.venv`)
- **Key Python Packages:**
  - `opencv-contrib-python` (Provides `cv2.face` and Haar Cascades)
  - `numpy` (Numerical array handling for image tensors)
  - `pyserial` (Serial port communication with ESP32)
- **Embedded Software:** Arduino IDE 2.x with ESP32 Board Support and `ESP32Servo` library.

---

## 8. Python Environment Activation Instructions

Your project already contains a configured Python virtual environment in the `.venv` folder.

To activate the virtual environment in PowerShell or Command Prompt:

### In PowerShell (Windows):
```powershell
# Navigate to the project directory
cd c:\Users\subha\OneDrive\Desktop\AI_Face_Recognition_Door_Lock

# Activate virtual environment
.\.venv\Scripts\Activate.ps1
```
*(If you see an execution policy warning in PowerShell, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and then run the activate command again).*

### In Windows Command Prompt (cmd.exe):
```cmd
cd c:\Users\subha\OneDrive\Desktop\AI_Face_Recognition_Door_Lock
.\.venv\Scripts\activate.bat
```

Once activated, your terminal prompt will display `(.venv)`.

---

## 9. How to Register a New Face

1. Ensure your webcam is not open in another application.
2. Run the capture script:
   ```powershell
   python capture_faces.py
   ```
3. Enter the name of the user to register (for example: `John_Doe` or `Alice`).
4. The webcam preview window will appear:
   - Position your face inside the green bounding rectangle.
   - Gently tilt your head slightly (left, right, slight up/down, smile, neutral expression) so varied angles are recorded.
   - The system automatically crops, converts each face to grayscale (200x200), and saves 100 sample images into `dataset/<user_name>/`.
5. Once 100 images are captured, the window will close automatically.
6. To register additional family members or team members, repeat step 2.

---

## 10. How to Train the Recognition Model

After capturing one or more faces:

1. Run the training script:
   ```powershell
   python train_model.py
   ```
2. The script will:
   - Scan all user directories inside `dataset/`.
   - Assign a unique numeric ID to each registered user.
   - Train the OpenCV LBPH Face Recognizer.
   - Save the trained binary model to `trainer/trainer.yml`.
   - Save the name-to-ID mapping to `trainer/labels.json`.
3. You will see a summary confirming all trained users.

---

## 11. How to Upload ESP32 Code Through Arduino IDE

1. **Install Arduino IDE:** Download and open Arduino IDE (v2.x recommended).
2. **Install ESP32 Board Package:**
   - Go to **File -> Preferences**.
   - In *Additional Boards Manager URLs*, add:
     `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
   - Open **Tools -> Board -> Boards Manager**, search for `esp32` by Espressif Systems, and click **Install**.
3. **Install ESP32Servo Library:**
   - Open **Sketch -> Include Library -> Manage Libraries...**
   - Search for **`ESP32Servo`** (by Kevin Harrington).
   - Click **Install**.
4. **Open the Project Sketch:**
   - In Arduino IDE, open `esp32_door_lock.ino` located in this project directory.
5. **Select Board and Port:**
   - Go to **Tools -> Board -> ESP32 Arduino -> DOIT ESP32 DEVKIT V1** (or your specific ESP32 board).
   - Go to **Tools -> Port** and select your ESP32 COM port (e.g., `COM3`).
6. **Upload the Code:**
   - Click the **Upload** arrow button (or press `Ctrl + U`).
   - *Note:* If the console displays `Connecting........_____.....`, press and hold the **BOOT** button on the ESP32 board until the flashing percentage begins, then release it.
7. Once upload is complete (`Done uploading`), open the **Serial Monitor** at **115200 baud** to confirm:
   ```
   [SYSTEM READY] Default state: LOCKED. Listening for serial commands...
   ```
8. **Close the Arduino Serial Monitor** before starting the Python application, because only one application can hold an open serial port at a time.

---

## 12. How to Identify the ESP32 COM Port

1. Press `Win + X` on your keyboard and select **Device Manager**.
2. Expand the **Ports (COM & LPT)** category.
3. Look for a device named **Silicon Labs CP210x USB to UART Bridge (COMx)** or **USB-SERIAL CH340 (COMx)**.
4. Note the number (e.g., `COM3`, `COM4`, `COM7`).
5. Open `config.py` in your project and update:
   ```python
   SERIAL_PORT = "COM3"  # Replace with your actual COM port
   ```

---

## 13. How to Run the Complete Project

1. Verify that your circuit is wired properly and external 5V power is connected.
2. Ensure ESP32 is flashed with `esp32_door_lock.ino` and plugged into the laptop via USB.
3. Make sure Arduino Serial Monitor is closed.
4. Activate `.venv` in your terminal:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
5. Launch the live controller:
   ```powershell
   python face_recognition.py
   ```
6. Stand in front of the laptop camera:
   - When an **authorized face** is recognized, the overlay turns **GREEN**, the ESP32 receives `UNLOCK`, the servo rotates to 90°, and the Green LED lights up.
   - After 5 seconds, the ESP32 automatically locks the servo back to 0° and illuminates the Red LED.
   - When an **unknown face** appears, the overlay turns **RED**, displaying `UNKNOWN PERSON`, the door remains securely locked, and the buzzer emits a warning beep.
7. Press **`Q`** at any time to exit the program cleanly.

---

## 14. Troubleshooting Common Errors

### 1. `SerialException: could not open port 'COMx': PermissionError`
- **Cause:** The Arduino IDE Serial Monitor or another program is holding the COM port open.
- **Fix:** Close Arduino Serial Monitor, Cura, or any terminal emulator connected to the ESP32.

### 2. `Could not open camera with index 0`
- **Cause:** Another program (Zoom, Microsoft Teams, Windows Camera app) is using the webcam, or your external webcam has a different index.
- **Fix:** Close background video apps. If using an external USB webcam, change `CAMERA_INDEX = 1` in `config.py`.

### 3. ESP32 Brownout Detector Reset (`Brownout detector was triggered`)
- **Cause:** The SG90 servo motor is drawing too much instantaneous current from the ESP32 onboard regulator.
- **Fix:** Power the SG90 servo motor from an independent, external 5V DC power supply. Connect all GND pins together.

### 4. `ModuleNotFoundError: No module named 'cv2'`
- **Cause:** Python is running outside the virtual environment.
- **Fix:** Run `.\.venv\Scripts\Activate.ps1` before executing Python scripts, or invoke directly using `.\.venv\Scripts\python.exe face_recognition.py`.

### 5. False Recognition / Low Accuracy
- **Fix:** In `config.py`, tune `CONFIDENCE_THRESHOLD`:
  - Lower value (e.g., `55.0` to `65.0`): Stricter security, fewer false positives.
  - Higher value (e.g., `75.0` to `80.0`): More lenient recognition.
  - Re-run `capture_faces.py` under standard room lighting for best accuracy.

---

## 15. Expected Output

### Console Output (`face_recognition.py`):
```text
============================================================
      AI FACE RECOGNITION - LIVE DOOR LOCK CONTROLLER
============================================================
[*] Loading trained LBPH face recognizer...
[*] Loading user labels...
[+] Loaded 1 registered user(s): ['Alice']
[*] Connecting to ESP32 on port COM3 at 115200 baud...
[+] Successfully connected to ESP32 on COM3!
[*] Starting webcam (Index 0)...

------------------------------------------------------------
 SYSTEM IS READY AND MONITORING.
 - Authorized user detected -> Sends 'UNLOCK' (Door opens for 5s)
 - Unknown face detected   -> Displays 'UNKNOWN' & Sounds Buzzer
 - Press 'Q' to exit cleanly.
------------------------------------------------------------

[EVENT] Authorized face 'Alice' recognized! (Distance: 42.6)
[SERIAL -> ESP32] Sent: 'UNLOCK'
```

### ESP32 Serial Monitor:
```text
=========================================
 ESP32 Door Lock Controller Starting... 
=========================================
[STATUS] Door LOCKED (Servo: 0 deg | Red LED: ON | Green LED: OFF)
[SYSTEM READY] Default state: LOCKED. Listening for serial commands...
[COMMAND RECEIVED] 'UNLOCK'
[STATUS] Door UNLOCKED (Servo: 90 deg | Green LED: ON | Red LED: OFF)
[TIMER] 5 seconds elapsed -> Auto-locking door.
[STATUS] Door LOCKED (Servo: 0 deg | Red LED: ON | Green LED: OFF)
```

---

## 16. Future Improvements

1. **Anti-Spoofing Liveness Detection:** Integrate blink detection (using eye aspect ratio EAR) to prevent photo/video spoofing attacks.
2. **Mobile App & Web Dashboard:** Deploy an ESP32 or Flask web dashboard showing entry logs with captured intruder timestamps.
3. **Emergency Override Keypad:** Connect a 4x4 matrix keypad or RFID reader directly to the ESP32 for dual-factor authentication.
4. **Push Notifications:** Send instant Telegram / Email alerts with snapshots whenever an unknown intruder triggers the warning alarm.

