# backend_model.py
"""
Backend / Hardware / ML Logic for Smart Security Portal
Stable Version (User Delete Fix + Telegram + Motor Auto OFF + cooldowns)
"""

import os
import time
import csv
import threading
import sqlite3
import requests
from PIL import Image
import numpy as np
import cv2
import serial

# ------------------ CONFIG ------------------
COM_PORT = "COM3"
BAUD = 9600
SERIAL_TIMEOUT = 1.0

# <- Set these to your bot token / chat id
TELEGRAM_TOKEN = "8014618311:AAHQb8Kzd4mjEejcilw0sLfDkrmOuSNhxyo"
TELEGRAM_CHAT_ID = "1986033285"

CASCADE_FILE = r"C:\Users\ankith\Desktop\FINAL PROJECT\haarcascade_frontalface_default.xml"

TRAINING_DIR = "TrainingImage"
TRAINER_DIR = "TrainingImageLabel"
TRAINER_FILE = os.path.join(TRAINER_DIR, "Trainer.yml")

USER_DB = "users.db"
USER_CSV = "UserDetails.csv"

CONF_THRESHOLD = 60

os.makedirs(TRAINING_DIR, exist_ok=True)
os.makedirs(TRAINER_DIR, exist_ok=True)

# ------------------ Serial ------------------
serial_conn = None
serial_lock = threading.Lock()

listener_thread = None
listener_stop = threading.Event()
serial_callback = None


def open_serial():
    """Try to open serial port; else show warning once."""
    global serial_conn
    try:
        serial_conn = serial.Serial(COM_PORT, BAUD, timeout=SERIAL_TIMEOUT)
        time.sleep(1)
        print(f"Serial opened {COM_PORT}@{BAUD}")
    except Exception as e:
        serial_conn = None
        ui_message(f"⚠ Hardware not connected ({e})")


def send_serial_cmd(cmd: str):
    """Send command to NodeMCU safely; attempt to open serial if closed."""
    with serial_lock:
        try:
            global serial_conn
            if serial_conn is None or not getattr(serial_conn, "is_open", False):
                # try open once
                open_serial()
                if serial_conn is None or not getattr(serial_conn, "is_open", False):
                    print("Serial not available, skipping send:", cmd)
                    return False
            serial_conn.write((cmd + "\n").encode())
            print("Serial sent:", cmd)
            return True
        except Exception as e:
            print("Serial write failed:", e)
            return False


def _listen_serial():
    """Background listener for keypad login."""
    if serial_conn is None or not getattr(serial_conn, "is_open", False):
        # nothing to do
        print("Serial listener: no serial port open, listener exiting.")
        return
    while not listener_stop.is_set():
        try:
            if serial_conn.in_waiting:
                line = serial_conn.read_until(b"\n").decode(errors="ignore").strip()
                if line and serial_callback:
                    serial_callback(line)
            time.sleep(0.05)
        except Exception as e:
            print("Serial listener error:", e)
            time.sleep(0.2)


def start_serial_listener(cb):
    global serial_callback, listener_thread
    serial_callback = cb
    listener_stop.clear()
    listener_thread = threading.Thread(target=_listen_serial, daemon=True)
    listener_thread.start()


def stop_serial_listener():
    listener_stop.set()


# ------------------ Telegram (robust) ------------------
def send_telegram(msg: str):
    """Send Telegram alert and print debug info."""
    if not TELEGRAM_TOKEN or TELEGRAM_TOKEN.startswith("YOUR_"):
        print("Telegram not configured; would send:", msg)
        return False
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {"chat_id": TELEGRAM_CHAT_ID, "text": msg}
        r = requests.post(url, data=payload, timeout=6)
        if r.status_code == 200:
            print("Telegram sent:", msg)
            return True
        else:
            print("Telegram failed:", r.status_code, r.text)
            return False
    except Exception as e:
        print("Telegram exception:", e)
        return False


# ------------------ User DB ------------------
def ensure_user_table():
    conn = sqlite3.connect(USER_DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()


def register_user(name, pw):
    ensure_user_table()
    conn = sqlite3.connect(USER_DB)
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users(username,password) VALUES (?,?)", (name, pw))
        conn.commit()
        conn.close()
        return True, "Registered"
    except Exception as e:
        conn.close()
        return False, str(e)


# ------------------ FACE CSV ------------------
def ensure_user_csv():
    """Create CSV with correct header if missing."""
    if not os.path.exists(USER_CSV):
        with open(USER_CSV, "w", newline="") as f:
            csv.writer(f).writerow(["Id", "Name"])


def list_users():
    """Return list of (ID, Name) safe from corrupt rows."""
    ensure_user_csv()
    users = []
    with open(USER_CSV, "r", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if not row or len(row) < 2:
                continue
            if row[0].isdigit():
                users.append((int(row[0]), row[1]))
    return users


def add_user_face_id(fid, name):
    """Add new face → CSV if not present."""
    ensure_user_csv()
    rows = []
    with open(USER_CSV, "r", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        rows = list(reader)

    # avoid duplicates and skip invalid rows
    for r in rows:
        if len(r) >= 1 and r[0].strip() == str(fid):
            return False

    with open(USER_CSV, "a", newline="") as f:
        csv.writer(f).writerow([fid, name])
    return True


def next_face_id():
    """Return next unused face ID."""
    ensure_user_csv()
    max_id = 0
    with open(USER_CSV, "r", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if not row or len(row) < 1:
                continue
            try:
                max_id = max(max_id, int(row[0]))
            except Exception:
                continue
    return max_id + 1


def name_from_id(fid):
    ensure_user_csv()
    with open(USER_CSV, "r", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) >= 2 and row[0].strip() == str(fid):
                return row[1]
    return "Unknown"


# ------------------ DELETE USER (SAFE) ------------------
def delete_user(face_id):
    """
    SAFE deletion:
      - ignore corrupt CSV rows
      - remove images matching face_id
      - retrain async
    """
    ensure_user_csv()
    cleaned = []
    with open(USER_CSV, "r", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if not row or len(row) < 2:
                continue
            if row[0].strip() != str(face_id):
                cleaned.append([row[0].strip(), row[1].strip()])

    with open(USER_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Id", "Name"])
        writer.writerows(cleaned)

    # Remove images
    for file in os.listdir(TRAINING_DIR):
        parts = file.split(".")
        if len(parts) >= 3 and parts[1] == str(face_id):
            try:
                os.remove(os.path.join(TRAINING_DIR, file))
            except Exception as e:
                print("Failed to remove image:", file, e)

    # Retrain model in background
    threading.Thread(target=train_worker, daemon=True).start()
    ui_message("User removed")


# ------------------ UI + Frames ------------------
ui_cb = None
frame_cb = None


def set_ui_message_callback(cb):
    global ui_cb
    ui_cb = cb


def ui_message(msg):
    if ui_cb:
        try:
            ui_cb(msg)
        except Exception as e:
            print("UI callback error:", e)
    else:
        print(msg)


def set_frame_callback(cb):
    global frame_cb
    frame_cb = cb


def _push_frame(frame_bgr):
    if frame_cb:
        try:
            frame_cb(frame_bgr)
        except Exception as e:
            print("Frame callback error:", e)


# ------------------ CAPTURE ------------------
def capture_worker(fid, name):
    add_user_face_id(fid, name)

    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        ui_message("⚠ Camera error")
        return

    det = cv2.CascadeClassifier(CASCADE_FILE)
    if det.empty():
        ui_message("⚠ Cascade missing")
        cam.release()
        return

    count = 0
    ui_message("Capturing images...")

    while count < 60:
        ok, img = cam.read()
        if not ok:
            break

        _push_frame(img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = det.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            count += 1
            try:
                cv2.imwrite(
                    os.path.join(TRAINING_DIR, f"{name}.{fid}.{count}.jpg"),
                    gray[y : y + h, x : x + w],
                )
            except Exception as e:
                print("Save image error:", e)

        time.sleep(0.02)

    cam.release()
    ui_message(f"Captured {count} images")


def capture_async(fid, name):
    threading.Thread(target=capture_worker, args=(fid, name), daemon=True).start()


# ------------------ TRAIN ------------------
def load_dataset():
    imgs = []
    ids = []
    for fname in os.listdir(TRAINING_DIR):
        if not fname.lower().endswith(".jpg"):
            continue
        parts = fname.split(".")
        if len(parts) < 3:
            continue
        try:
            fid = int(parts[1])
            img = np.array(
                Image.open(os.path.join(TRAINING_DIR, fname)).convert("L"), "uint8"
            )
            imgs.append(img)
            ids.append(fid)
        except Exception:
            continue
    return imgs, ids


def train_worker():
    try:
        rec = cv2.face.LBPHFaceRecognizer_create()
    except Exception:
        ui_message("⚠ Install opencv-contrib-python (cv2.face missing)")
        return

    imgs, ids = load_dataset()
    if not imgs:
        ui_message("⚠ No images to train")
        return

    try:
        rec.train(imgs, np.array(ids))
        rec.save(TRAINER_FILE)
        ui_message("Training completed")
    except Exception as e:
        ui_message(f"⚠ Training failed: {e}")


def train_async():
    threading.Thread(target=train_worker, daemon=True).start()


# ------------------ TRACKING (with cooldowns + motor auto-off) ------------------
stop_track = threading.Event()
_last_auth_time = 0.0
_last_unauth_time = 0.0
AUTH_COOLDOWN = 4.0  # seconds minimum between same telegram/UI messages


def track_worker():
    global _last_auth_time, _last_unauth_time
    stop_track.clear()

    if not os.path.exists(TRAINER_FILE):
        ui_message("⚠ Train first")
        return

    det = cv2.CascadeClassifier(CASCADE_FILE)
    if det.empty():
        ui_message("⚠ Cascade missing")
        return

    try:
        rec = cv2.face.LBPHFaceRecognizer_create()
        rec.read(TRAINER_FILE)
    except Exception as e:
        ui_message(f"⚠ Recognizer load failed: {e}")
        return

    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        ui_message("⚠ Camera error")
        return

    ui_message("Tracking started")

    while not stop_track.is_set():
        ok, img = cam.read()
        if not ok:
            break

        _push_frame(img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = det.detectMultiScale(gray, 1.2, 5)

        for (x, y, w, h) in faces:
            try:
                fid, conf = rec.predict(gray[y : y + h, x : x + w])
            except Exception as e:
                print("Predict error:", e)
                continue

            now = time.time()
            # Authorized
            if conf < CONF_THRESHOLD:
                name = name_from_id(fid)
                ui_message(f"Authorized {name}")

                if now - _last_auth_time > AUTH_COOLDOWN:
                    _last_auth_time = now
                    # Telegram
                    send_telegram(f"✔ Authorized Entry: {name}")

                # Motor ON
                send_serial_cmd("ON")
                # schedule single auto-off (does not cancel previous timers; safe)
                threading.Timer(15.0, lambda: send_serial_cmd("OFF")).start()

            # Unauthorized
            else:
                ui_message("Unauthorized")
                if now - _last_unauth_time > AUTH_COOLDOWN:
                    _last_unauth_time = now
                    send_telegram("❌ Unauthorized person detected!")
                send_serial_cmd("OFF")

        time.sleep(0.02)

    cam.release()
    ui_message("Tracking stopped")


def start_tracking():
    threading.Thread(target=track_worker, daemon=True).start()


def stop_tracking():
    stop_track.set()


# ------------------ Startup / Shutdown ------------------
def init_backend():
    ensure_user_table()
    ensure_user_csv()
    open_serial()


def shutdown_backend():
    stop_tracking()
    stop_serial_listener()
    try:
        if serial_conn and getattr(serial_conn, "is_open", False):
            serial_conn.close()
    except Exception:
        pass
    set_frame_callback(None)
    print("Backend shutdown complete")