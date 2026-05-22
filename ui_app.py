# ui_app.py
"""
Smart Security Portal UI (Center Camera Layout, Stable)
- Register → Capture → Train
- Face Login (Start / Stop)
- Keypad Login (Manual OFF)
- Users Dashboard
- Camera preview for Capture + Face Login
- Voice + Beep feedback
"""

import threading
import customtkinter as ctk
from tkinter import messagebox
from PIL import Image
import cv2
import winsound

import backend_model as backend

# ------------------ THEME ------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#050814"
TEXT = "#E6EBFF"
TEXT2 = "#9BA3C5"
ACCENT_BLUE = "#0066FF"
ACCENT_RED = "#FF0033"
SUCCESS_GREEN = "#00FF66"

TITLE_FONT = None
SUBTITLE_FONT = None
BODY_FONT = None
BUTTON_FONT = None

VOICE = {"enabled": False}

# UI references
current_preview_label = None
cap_status_label = None
face_preview_label = None
login_status_label = None
pwd_status_label = None
pwd_buffer_label = None
pwd_motor_label = None

# ------------------ VOICE ------------------
import pyttsx3
_voice = pyttsx3.init()


def speak(msg: str):
    if not VOICE["enabled"]:
        return

    def _run():
        try:
            _voice.say(msg)
            _voice.runAndWait()
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


# ------------------ BEEPS ------------------
def beep_ok():
    try:
        winsound.Beep(1000, 120)
    except Exception:
        pass


def beep_bad():
    try:
        winsound.Beep(400, 180)
    except Exception:
        pass


# ------------------ CAMERA FRAME SHARING ------------------
_last_frame = None
_frame_lock = threading.Lock()


def frame_from_backend(frame_bgr):
    """Called by backend with BGR frame."""
    global _last_frame
    with _frame_lock:
        _last_frame = frame_bgr.copy()


backend.set_frame_callback(frame_from_backend)


def get_frame_rgb():
    with _frame_lock:
        if _last_frame is None:
            return None
        return cv2.cvtColor(_last_frame, cv2.COLOR_BGR2RGB)


def make_ctk_image(frame_rgb, label):
    """Resize frame to fit label and convert to CTkImage."""
    h, w, _ = frame_rgb.shape
    lw, lh = label.winfo_width(), label.winfo_height()
    if lw < 50 or lh < 50:      # first few frames
        lw, lh = 600, 360
    scale = min(lw / w, lh / h)
    nw, nh = int(w * scale), int(h * scale)
    resized = cv2.resize(frame_rgb, (nw, nh))
    return ctk.CTkImage(Image.fromarray(resized), size=(nw, nh))


# ------------------ BACKEND → UI MESSAGES ------------------
def ui_msg(msg: str):
    global cap_status_label, login_status_label
    print("UI:", msg)
    low = msg.lower()
    color = TEXT2

    if "⚠" in msg or "error" in low:
        color = ACCENT_RED
    elif "captured" in low or "training completed" in low:
        color = SUCCESS_GREEN
    elif "authorized" in low:
        color = SUCCESS_GREEN
    elif "unauthorized" in low:
        color = ACCENT_RED

    # Capture page status
    if cap_status_label and cap_status_label.winfo_exists():
        cap_status_label.configure(text=msg, text_color=color)

    # Face login status
    if login_status_label and login_status_label.winfo_exists():
        login_status_label.configure(text=msg, text_color=color)

    # Voice + beeps
    if "capturing" in low:
        speak("Capturing images")
    elif "captured" in low:
        speak("Capture completed")
        beep_ok()
    elif "training model" in low:
        speak("Training started")
    elif "training completed" in low:
        speak("Training completed")
        beep_ok()
    elif "tracking started" in low:
        speak("Tracking started")
    elif "tracking stopped" in low:
        speak("Tracking stopped")
    elif "authorized" in low:
        speak("Access granted")
        beep_ok()
    elif "unauthorized" in low:
        speak("Unauthorized person detected")
        beep_bad()


backend.set_ui_message_callback(ui_msg)


# ------------------ SERIAL EVENTS (KEYPAD LOGIN) ------------------
def serial_event(line: str):
    global pwd_status_label, pwd_buffer_label, pwd_motor_label
    s = line.strip()
    print("Serial:", s)

    if s == "ENTER PASS":
        if pwd_status_label and pwd_status_label.winfo_exists():
            pwd_status_label.configure(text="Enter password on keypad")
        if pwd_buffer_label and pwd_buffer_label.winfo_exists():
            pwd_buffer_label.configure(text="----")
        speak("Enter password on keypad")

    elif s == "PASS OK":
        if pwd_status_label and pwd_status_label.winfo_exists():
            pwd_status_label.configure(text="Password correct")
        if pwd_motor_label and pwd_motor_label.winfo_exists():
            pwd_motor_label.configure(text="MOTOR: ON", text_color=SUCCESS_GREEN)
        speak("Password accepted")
        beep_ok()

    elif s == "PASS WRONG":
        if pwd_status_label and pwd_status_label.winfo_exists():
            pwd_status_label.configure(text="Wrong password")
        if pwd_motor_label and pwd_motor_label.winfo_exists():
            pwd_motor_label.configure(text="MOTOR: OFF", text_color=ACCENT_RED)
        speak("Wrong password")
        beep_bad()

    elif s.isdigit():
        if pwd_buffer_label and pwd_buffer_label.winfo_exists():
            pwd_buffer_label.configure(text="*" * len(s))


# ------------------ SMALL HELPERS ------------------
def make_button(parent, text, cmd, color="blue", w=220):
    fg = ACCENT_BLUE if color == "blue" else ACCENT_RED
    return ctk.CTkButton(
        parent,
        text=text,
        command=cmd,
        width=w,
        height=44,
        fg_color=fg,
        text_color="black",
        corner_radius=12,
        font=BUTTON_FONT,
    )


def make_window_common(win, title, size="900x560"):
    win.title(title)
    win.geometry(size)
    win.configure(fg_color=BG)
    win.lift()
    win.after(100, win.lift)


# =====================================================================================
#                                      HOME
# =====================================================================================
def home():
    backend.init_backend()
    backend.start_serial_listener(serial_event)

    global TITLE_FONT, SUBTITLE_FONT, BODY_FONT, BUTTON_FONT

    root = ctk.CTk()
    make_window_common(root, "Smart Security Portal", "900x560")

    TITLE_FONT = ctk.CTkFont(size=26, weight="bold")
    SUBTITLE_FONT = ctk.CTkFont(size=18, weight="bold")
    BODY_FONT = ctk.CTkFont(size=14)
    BUTTON_FONT = ctk.CTkFont(size=14, weight="bold")

    ctk.CTkLabel(
        root, text="SMART SECURITY PORTAL", font=TITLE_FONT, text_color=TEXT
    ).pack(pady=18)

    card = ctk.CTkFrame(root, fg_color="#0B1020", corner_radius=16)
    card.pack(expand=True, fill="both", padx=40, pady=20)

    make_button(card, "📝 Register", register_page).pack(pady=12)
    make_button(card, "🔐 Login", login_page).pack(pady=12)
    make_button(card, "👥 Users Dashboard", users_page).pack(pady=12)
    make_button(
        card,
        "Exit",
        lambda: (backend.shutdown_backend(), root.destroy()),
        "red",
        200,
    ).pack(pady=20)

    root.mainloop()


# =====================================================================================
#                                      REGISTER
# =====================================================================================
def register_page():
    win = ctk.CTkToplevel()
    make_window_common(win, "Register", "380x300")

    ctk.CTkLabel(
        win, text="Register User", font=SUBTITLE_FONT, text_color=TEXT
    ).pack(pady=10)

    e_name = ctk.CTkEntry(win, placeholder_text="Username", width=240)
    e_pw = ctk.CTkEntry(win, placeholder_text="Password", show="*", width=240)
    e_cf = ctk.CTkEntry(win, placeholder_text="Confirm Password", show="*", width=240)

    for e in (e_name, e_pw, e_cf):
        e.pack(pady=5)

    def next_capture():
        u, p, c = e_name.get(), e_pw.get(), e_cf.get()
        if not u or not p or not c:
            return messagebox.showerror("Error", "All fields are required")
        if p != c:
            return messagebox.showerror("Error", "Passwords do not match")

        ok, msg = backend.register_user(u, p)
        if not ok:
            return messagebox.showerror("Error", msg)

        fid = backend.next_face_id()
        win.destroy()
        capture_page(u, fid)

    make_button(win, "Next → Capture", next_capture, "blue", 210).pack(pady=12)
    make_button(win, "Back", win.destroy, "red", 150).pack(pady=6)


# =====================================================================================
#                                   USERS DASHBOARD
# =====================================================================================
def users_page():
    users = backend.list_users()
    if not users:
        return messagebox.showinfo("Users", "No registered users")

    win = ctk.CTkToplevel()
    make_window_common(win, "Users Dashboard", "600x380")

    sf = ctk.CTkScrollableFrame(win, fg_color="#101827")
    sf.pack(expand=True, fill="both", padx=20, pady=16)

    for fid, name in users:
        row = ctk.CTkFrame(sf, fg_color="#0D1323", corner_radius=10)
        row.pack(fill="x", pady=4, padx=2)

        ctk.CTkLabel(row, text=f"[{fid}] {name}", text_color=TEXT).pack(
            side="left", padx=12
        )

        def remove(fid=fid, uname=name):
            if messagebox.askyesno("Delete", f"Remove user {uname}?"):
                backend.delete_user(fid)
                win.destroy()
                users_page()

        make_button(row, "Delete", remove, "red", 90).pack(side="right", padx=8)

    make_button(win, "Close", win.destroy, "red", 160).pack(pady=8)


# =====================================================================================
#                             CAPTURE + TRAIN (CENTER CAMERA)
# =====================================================================================
def capture_page(name: str, fid: int):
    global current_preview_label, cap_status_label
    VOICE["enabled"] = True

    win = ctk.CTkToplevel()
    make_window_common(win, "Capture Faces", "900x600")

    ctk.CTkLabel(
        win,
        text=f"Capture: {name} (ID {fid})",
        font=SUBTITLE_FONT,
        text_color=TEXT,
    ).pack(pady=8)

    cap_status_label = ctk.CTkLabel(
        win, text="Ready for capture", font=BODY_FONT, text_color=TEXT2
    )
    cap_status_label.pack(pady=4)

    # Center camera area
    cam_frame = ctk.CTkFrame(win, fg_color="#101827", corner_radius=16, width=640,height=360)
    cam_frame.pack(padx=20, pady=(10,5)) 
    cam_frame.pack_propagate(False)

    current_preview_label = ctk.CTkLabel(
        cam_frame, text="Camera starting...", text_color=TEXT2
    )
    current_preview_label.pack(expand=True)

    # Bottom buttons row
    btn_row = ctk.CTkFrame(win, fg_color="transparent")
    btn_row.pack(pady=10)

    def do_capture():
        ui_msg("Capturing images...")
        backend.capture_async(fid, name)

    def do_train():
        backend.train_async()  # worker sends its own messages

    def go_back():
        VOICE["enabled"] = False
        win.destroy()

    make_button(btn_row, "📸 Capture", do_capture, "blue", 200).pack(
        side="left", padx=10
    )
    make_button(btn_row, "🧠 Train", do_train, "blue", 200).pack(
        side="left", padx=10
    )
    make_button(btn_row, "Back", go_back, "red", 150).pack(side="left", padx=10)

    # Preview loop
    def preview():
        fr = get_frame_rgb()
        if fr is not None and current_preview_label.winfo_exists():
            img_ctk = make_ctk_image(fr, current_preview_label)
            current_preview_label.configure(image=img_ctk, text="")
        if current_preview_label.winfo_exists():
            current_preview_label.after(40, preview)

    preview()
    win.protocol("WM_DELETE_WINDOW", go_back)


# =====================================================================================
#                                      LOGIN MENU
# =====================================================================================
def login_page():
    win = ctk.CTkToplevel()
    make_window_common(win, "Login", "380x260")

    ctk.CTkLabel(
        win, text="Choose Login Mode", font=SUBTITLE_FONT, text_color=TEXT
    ).pack(pady=12)

    make_button(win, "😀 Face Login", face_login_page).pack(pady=10)
    make_button(win, "🔢 Password Login", keypad_login_page).pack(pady=10)
    make_button(win, "Back", win.destroy, "red", 150).pack(pady=8)


# =====================================================================================
#                                      FACE LOGIN
# =====================================================================================
def face_login_page():
    global face_preview_label, login_status_label
    VOICE["enabled"] = True

    win = ctk.CTkToplevel()
    make_window_common(win, "Face Login", "900x600")

    login_status_label = ctk.CTkLabel(
        win, text="Press START to begin tracking", font=BODY_FONT, text_color=TEXT2
    )
    login_status_label.pack(pady=6)

    # Center camera area
    cam_frame = ctk.CTkFrame(win, fg_color="#101827", corner_radius=16,width=640, height=360)
    cam_frame.pack(padx=20, pady=(10,5))
    cam_frame.pack_propagate(False)

    face_preview_label = ctk.CTkLabel(
        cam_frame, text="Camera initializing...", text_color=TEXT2
    )
    face_preview_label.pack(expand=True)

    # Buttons row
    btn_row = ctk.CTkFrame(win, fg_color="transparent")
    btn_row.pack(pady=10)

    def start_track():
        backend.start_tracking()
        ui_msg("Tracking started")

    def stop_track():
        backend.stop_tracking()
        ui_msg("Tracking stopped")

    def close_win():
        VOICE["enabled"] = False
        backend.stop_tracking()
        win.destroy()

    make_button(btn_row, "▶ Start", start_track, "blue", 140).pack(
        side="left", padx=8
    )
    make_button(btn_row, "⏹ Stop", stop_track, "red", 140).pack(
        side="left", padx=8
    )
    make_button(btn_row, "Close", close_win, "red", 140).pack(
        side="left", padx=8
    )

    def preview():
        fr = get_frame_rgb()
        if fr is not None and face_preview_label.winfo_exists():
            img_ctk = make_ctk_image(fr, face_preview_label)
            face_preview_label.configure(image=img_ctk, text="")
        if face_preview_label.winfo_exists():
            face_preview_label.after(40, preview)

    preview()
    win.protocol("WM_DELETE_WINDOW", close_win)


# =====================================================================================
#                              KEYPAD / PASSWORD LOGIN
# =====================================================================================
def keypad_login_page():
    global pwd_status_label, pwd_buffer_label, pwd_motor_label
    VOICE["enabled"] = True

    win = ctk.CTkToplevel()
    make_window_common(win, "Keypad Login", "480x320")

    ctk.CTkLabel(
        win, text="Hardware Keypad Login", font=SUBTITLE_FONT, text_color=TEXT
    ).pack(pady=10)

    pwd_status_label = ctk.CTkLabel(
        win, text="Press push button on hardware", font=BODY_FONT, text_color=TEXT2
    )
    pwd_status_label.pack(pady=8)

    pwd_buffer_label = ctk.CTkLabel(
        win,
        text="----",
        font=ctk.CTkFont(size=26, weight="bold"),
        text_color=ACCENT_BLUE,
    )
    pwd_buffer_label.pack(pady=8)

    pwd_motor_label = ctk.CTkLabel(
        win, text="MOTOR: OFF", font=BODY_FONT, text_color=ACCENT_RED
    )
    pwd_motor_label.pack(pady=10)

    def manual_off():
        backend.send_serial_cmd("OFF")
        if pwd_motor_label and pwd_motor_label.winfo_exists():
            pwd_motor_label.configure(text="MOTOR: OFF", text_color=ACCENT_RED)
        speak("Motor off")

    make_button(win, "Manual Motor OFF", manual_off, "red", 220).pack(pady=10)
    make_button(win, "Close", win.destroy, "red", 160).pack(pady=6)

    def on_close():
        global pwd_status_label, pwd_buffer_label, pwd_motor_label
        VOICE["enabled"] = False
        pwd_status_label = None
        pwd_buffer_label = None
        pwd_motor_label = None
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_close)


# =====================================================================================
# MAIN
# =====================================================================================
if __name__ == "__main__":
    home()