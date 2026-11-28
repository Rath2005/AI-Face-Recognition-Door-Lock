/*
 * =====================================================================================
 * Project: AI-Based Face Recognition Door Lock Using ESP32
 * File: esp32_door_lock.ino
 * Target Board: ESP32 DevKit V1
 *
 * HARDWARE CONNECTIONS:
 * - Servo Signal (Orange/Yellow): GPIO 18
 * - Red LED (Anode via 220-330 ohm resistor): GPIO 26
 * - Green LED (Anode via 220-330 ohm resistor): GPIO 25
 * - Buzzer (+ positive terminal): GPIO 27
 * - Servo VCC (Red): External 5V Regulated Power Supply
 * - Servo GND (Brown/Black): Common Ground with ESP32 GND
 * - ESP32 GND: Common Ground with External 5V Power Supply GND
 * - All LED/Buzzer Cathodes (-): Connected to ESP32 GND
 *
 * SERIAL COMMAND PROTOCOL (115200 Baud):
 * - "UNLOCK\n"  -> Unlocks the door for 5 seconds, turns Green LED ON, Red LED OFF.
 * - "UNKNOWN\n" -> Sounds the warning buzzer, keeps door LOCKED, Red LED ON.
 *
 * REQUIRED ARDUINO LIBRARY:
 * In Arduino IDE -> Sketch -> Include Library -> Manage Libraries -> Search for:
 * "ESP32Servo" by Kevin Harrington -> Click Install.
 * =====================================================================================
 */

#include <ESP32Servo.h>

// ==========================================
// PIN DEFINITIONS
// ==========================================
const int SERVO_PIN = 18;     // Servo motor signal pin
const int RED_LED_PIN = 26;   // Red LED (Indicates LOCKED or ACCESS DENIED)
const int GREEN_LED_PIN = 25; // Green LED (Indicates UNLOCKED or ACCESS GRANTED)
const int BUZZER_PIN = 27;    // Buzzer pin for alerts

// ==========================================
// CONFIGURATION CONSTANTS
// ==========================================
const int LOCKED_ANGLE = 0;       // Angle in degrees for locked door position
const int UNLOCKED_ANGLE = 90;    // Angle in degrees for unlocked door position
const unsigned long AUTO_LOCK_DELAY = 5000; // Auto-lock after 5000 ms (5 seconds)

// ==========================================
// STATE VARIABLES
// ==========================================
Servo doorServo;
bool isUnlocked = false;
unsigned long unlockTimestamp = 0;

// Buzzer alert state variables (non-blocking)
bool isBuzzerActive = false;
unsigned long buzzerStartTime = 0;
int buzzerBeepStep = 0;
unsigned long lastBuzzerStepTime = 0;

// Serial input buffer
String inputBuffer = "";

// ==========================================
// FUNCTION DECLARATIONS
// ==========================================
void lockDoor();
void unlockDoor();
void triggerUnknownAlert();
void updateBuzzer();
void processCommand(String cmd);

void setup() {
  // Initialize Serial Communication at 115200 Baud
  Serial.begin(115200);
  delay(500);

  Serial.println("=========================================");
  Serial.println(" ESP32 Door Lock Controller Starting... ");
  Serial.println("=========================================");

  // Initialize LED & Buzzer pins as OUTPUT
  pinMode(RED_LED_PIN, OUTPUT);
  pinMode(GREEN_LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(RED_LED_PIN, LOW);
  digitalWrite(GREEN_LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);

  // Allocate hardware PWM timers for ESP32Servo
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);

  // Standard 50Hz servo configuration (period = 20ms)
  doorServo.setPeriodHertz(50);
  doorServo.attach(SERVO_PIN, 500, 2400); // Standard SG90 micro-servo pulse widths (500us - 2400us)

  // Initial State: Door LOCKED
  lockDoor();

  Serial.println("[SYSTEM READY] Default state: LOCKED. Listening for serial commands...");
}

void loop() {
  // 1. Check for incoming Serial Data from Python
  while (Serial.available() > 0) {
    char inChar = (char)Serial.read();

    if (inChar == '\n' || inChar == '\r') {
      inputBuffer.trim();
      if (inputBuffer.length() > 0) {
        processCommand(inputBuffer);
      }
      inputBuffer = "";
    } else {
      // Prevent buffer overflow
      if (inputBuffer.length() < 64) {
        inputBuffer += inChar;
      }
    }
  }

  // 2. Non-blocking Auto-Lock Timer Check
  if (isUnlocked && (millis() - unlockTimestamp >= AUTO_LOCK_DELAY)) {
    Serial.println("[TIMER] 5 seconds elapsed -> Auto-locking door.");
    lockDoor();
  }

  // 3. Update Non-blocking Buzzer Pattern
  updateBuzzer();
}

/**
 * Locks the door: Rotates servo to locked position, Red LED ON, Green LED OFF.
 */
void lockDoor() {
  doorServo.write(LOCKED_ANGLE);
  digitalWrite(RED_LED_PIN, HIGH);
  digitalWrite(GREEN_LED_PIN, LOW);
  isUnlocked = false;
  Serial.println("[STATUS] Door LOCKED (Servo: 0 deg | Red LED: ON | Green LED: OFF)");
}

/**
 * Unlocks the door: Rotates servo to unlocked position, Green LED ON, Red LED OFF.
 */
void unlockDoor() {
  doorServo.write(UNLOCKED_ANGLE);
  digitalWrite(GREEN_LED_PIN, HIGH);
  digitalWrite(RED_LED_PIN, LOW);
  isUnlocked = true;
  unlockTimestamp = millis(); // Reset 5-second timer
  Serial.println("[STATUS] Door UNLOCKED (Servo: 90 deg | Green LED: ON | Red LED: OFF)");
}

/**
 * Triggers a distinctive 2-beep warning on the buzzer when an unknown face is detected.
 */
void triggerUnknownAlert() {
  if (!isBuzzerActive) {
    isBuzzerActive = true;
    buzzerBeepStep = 1;
    lastBuzzerStepTime = millis();
    digitalWrite(BUZZER_PIN, HIGH);
    Serial.println("[ALERT] Unknown person detected! Buzzer warning triggered.");
  }
}

/**
 * Handles buzzer cadence non-blockingly without halting millis() or servo execution.
 * Beep pattern: BEEP (120ms) -> SILENCE (80ms) -> BEEP (120ms) -> OFF
 */
void updateBuzzer() {
  if (!isBuzzerActive) return;

  unsigned long now = millis();
  unsigned long elapsed = now - lastBuzzerStepTime;

  switch (buzzerBeepStep) {
    case 1: // First beep active
      if (elapsed >= 120) {
        digitalWrite(BUZZER_PIN, LOW);
        lastBuzzerStepTime = now;
        buzzerBeepStep = 2; // Pause between beeps
      }
      break;

    case 2: // Pause
      if (elapsed >= 80) {
        digitalWrite(BUZZER_PIN, HIGH);
        lastBuzzerStepTime = now;
        buzzerBeepStep = 3; // Second beep active
      }
      break;

    case 3: // Second beep active
      if (elapsed >= 120) {
        digitalWrite(BUZZER_PIN, LOW);
        buzzerBeepStep = 0;
        isBuzzerActive = false; // Finished pattern
      }
      break;

    default:
      digitalWrite(BUZZER_PIN, LOW);
      isBuzzerActive = false;
      buzzerBeepStep = 0;
      break;
  }
}

/**
 * Validates and executes commands received from Python.
 */
void processCommand(String cmd) {
  cmd.toUpperCase();
  Serial.print("[COMMAND RECEIVED] '");
  Serial.print(cmd);
  Serial.println("'");

  if (cmd == "UNLOCK") {
    unlockDoor();
  } 
  else if (cmd == "LOCK") {
    lockDoor();
  } 
  else if (cmd == "UNKNOWN") {
    triggerUnknownAlert();
  } 
  else if (cmd == "PING") {
    Serial.println("PONG");
  } 
  else {
    Serial.print("[WARNING] Ignored unrecognized command: ");
    Serial.println(cmd);
  }
}

