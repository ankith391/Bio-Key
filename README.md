# 🚗🔐 Bio-Key Vehicle Starter System

### AI-Based Smart Vehicle Security Using Face Recognition, IoT, and NodeMCU

---

## 📌 Project Overview

The **Bio-Key Vehicle Starter System** is an intelligent vehicle security solution that uses **real-time face recognition** to authenticate drivers before allowing vehicle ignition.
The system combines **Artificial Intelligence**, **Computer Vision**, **IoT**, and **Embedded Systems** to provide a secure, automated, and user-friendly vehicle access mechanism.

The project uses:

* **Python** for application logic
* **OpenCV + LBPH** for face detection and recognition
* **NodeMCU (ESP8266)** for motor/relay control
* **CustomTkinter** for modern GUI
* **Ubidots IoT Dashboard** for cloud monitoring
* **Telegram Bot** for instant security alerts
* **SQLite Database** for user authentication

Only authorized users can start the vehicle. Unauthorized access attempts are blocked and reported instantly.

---

# ✨ Features

✅ Real-time Face Detection & Recognition
✅ Secure Vehicle Starter Control
✅ Login & Registration System
✅ Dataset Image Capture
✅ LBPH Face Model Training
✅ NodeMCU Serial Communication
✅ Relay-Based Motor/Ignition Control
✅ IoT Dashboard Integration (Ubidots)
✅ Telegram Security Alerts
✅ Unknown Face Snapshot Storage
✅ Professional GUI using CustomTkinter
✅ Real-Time Monitoring & Authentication

---

# 🧠 Technologies Used

| Technology       | Purpose                      |
| ---------------- | ---------------------------- |
| Python           | Main application logic       |
| OpenCV           | Face detection & recognition |
| LBPH Algorithm   | Face recognition model       |
| CustomTkinter    | Modern graphical UI          |
| SQLite           | User authentication database |
| CSV              | Face ID–Name mapping         |
| NodeMCU ESP8266  | Embedded motor control       |
| Relay Module     | Ignition switching           |
| Ubidots API      | IoT cloud dashboard          |
| Telegram Bot API | Real-time alerts             |
| Haarcascade      | Face detection classifier    |

---

# 🏗️ System Architecture

```text
            ┌────────────────────┐
            │   Webcam Camera    │
            └─────────┬──────────┘
                      │
                      ▼
          ┌──────────────────────┐
          │  OpenCV Face Detect  │
          └─────────┬────────────┘
                    │
                    ▼
       ┌──────────────────────────┐
       │ LBPH Face Recognition    │
       └─────────┬────────────────┘
                 │
      ┌──────────┴───────────┐
      │                      │
      ▼                      ▼
Authorized              Unauthorized
      │                      │
      ▼                      ▼
NodeMCU → Relay → Motor   Alert + Block
      │                      │
      ▼                      ▼
Vehicle Starts        Telegram + IoT Alert
```

---

# ⚙️ Hardware Requirements

* Webcam / USB Camera
* NodeMCU ESP8266
* Relay Module
* DC Motor / Vehicle Ignition Model
* Jumper Wires
* Breadboard / PCB
* Laptop / PC

---

# 💻 Software Requirements

* Python 3.10+
* OpenCV Contrib Python
* CustomTkinter
* NumPy
* Pillow
* SQLite3
* Requests
* PySerial
* Ubidots SDK

---


# 🔐 Authentication Workflow

## 1️⃣ User Registration

* User creates account using username & password
* Credentials stored securely in SQLite database

---

## 2️⃣ Face Dataset Collection

* User enters:

  * ID
  * Name
* System captures 60 face images
* Images stored in `TrainingImage/`

---

## 3️⃣ Face Training

* LBPH algorithm trains using captured images
* Model saved as:

```bash
TrainingImageLabel/Trainner.yml
```

---

## 4️⃣ Real-Time Recognition

* Webcam continuously detects faces
* LBPH predicts user identity

### ✔ Authorized User

* Green rectangle displayed
* Vehicle ignition enabled
* Ubidots updated
* Telegram alert sent

### ❌ Unauthorized User

* Red rectangle displayed
* Ignition blocked
* Unknown image stored
* Telegram warning sent

---

# 🔌 NodeMCU Communication

Python communicates with NodeMCU through **Serial Communication**.

### Commands Sent

| Command | Action        |
| ------- | ------------- |
| ON      | Start Vehicle |
| OFF     | Stop Vehicle  |

NodeMCU controls a relay connected to the ignition/motor system.

---

# ☁️ IoT Dashboard (Ubidots)

The project updates Ubidots cloud in real time:

| Value | Meaning           |
| ----- | ----------------- |
| 1     | Authorized User   |
| 0     | Unauthorized User |

This enables:

* Remote monitoring
* Event logging
* Smart analytics

---

# 📩 Telegram Alerts

The system sends instant notifications:

### Authorized:

```text
Authorized person detected
```

### Unauthorized:

```text
Unauthorized person detected!
```

This improves real-time security monitoring.

---

# 🧪 Face Recognition Algorithm

## LBPH (Local Binary Pattern Histogram)

LBPH was selected because:

* Fast real-time performance
* Works well in low-light environments
* Efficient for embedded systems
* High accuracy with smaller datasets
* Lightweight compared to deep learning models

---

# 🚀 Installation & Setup

## 1️⃣ Clone Repository

```bash
git clone https://github.com/yourusername/BioKey-VehicleStarter.git
cd BioKey-VehicleStarter
```

---

## 2️⃣ Install Dependencies

```bash
pip install opencv-contrib-python
pip install customtkinter
pip install pillow
pip install numpy
pip install requests
pip install pyserial
pip install ubidots
```

---

## 3️⃣ Configure Settings

Inside `face_ui_with_serial.py`:

```python
COM_PORT = "COM3"
TELEGRAM_TOKEN = "YOUR_TOKEN"
TELEGRAM_CHAT_ID = "YOUR_CHAT_ID"
UBIDOTS_TOKEN = "YOUR_UBIDOTS_TOKEN"
```

---

## 4️⃣ Run the Project

```bash
python face_ui_with_serial.py
```

---

# 📸 Screenshots

## Home Screen

* Register
* Login
* Quit

## Dashboard

* Capture Images
* Train Model
* Start Tracking
* Motor Control

## Real-Time Recognition

* Authorized → Green Box
* Unauthorized → Red Box

---

# 🔒 Security Features

✅ Face-Based Vehicle Access
✅ Real-Time Intruder Detection
✅ Telegram Warning System
✅ IoT Monitoring
✅ Unknown Face Logging
✅ Secure Login Authentication
✅ Motor Locking Mechanism

---

# 📈 Future Enhancements

* Deep Learning Face Recognition (FaceNet / ArcFace)
* Anti-Spoof Detection
* Cloud Database Integration
* Mobile App Control
* GPS Vehicle Tracking
* Voice Authentication
* RFID + Face Hybrid Security
* ESP32-CAM Integration

---

# 🎯 Applications

* Smart Vehicle Security
* Anti-Theft Systems
* Restricted Vehicle Access
* Smart Garage Systems
* IoT-Based Transportation Security
* Secure Fleet Management

---

# 📚 Conclusion

The **Bio-Key Vehicle Starter System** demonstrates a complete integration of **Artificial Intelligence**, **Computer Vision**, **IoT**, and **Embedded Systems** for modern vehicle security applications.

The project successfully:

* Authenticates drivers using facial recognition
* Prevents unauthorized vehicle access
* Controls ignition through NodeMCU and relay
* Sends real-time alerts and cloud updates

This system provides a scalable and practical solution for future intelligent transportation and smart security systems.

---

# 👨‍💻 Developed By

### Ankith Kumar

AI & IoT Enthusiast | Python Developer | Computer Vision Developer

---

# 📜 License

This project is developed for educational and research purposes.
