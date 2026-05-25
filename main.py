import sys
import subprocess

# =========================
# AUTO INSTALL DEPENDENCIES
# =========================
required_packages = ["keyboard", "pygetwindow", "pywin32"]

for package in required_packages:
    try:
        __import__(package)
    except ImportError:
        print(f"[INSTALLING] {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# =========================
# IMPORTS
# =========================
import keyboard
import sqlite3
import time
from datetime import datetime
import pygetwindow as gw
import threading
import tkinter as tk
from tkinter import ttk

# =========================
# CONFIG
# =========================
DB_NAME = "typing_history.db"

paused = False
current_text = ""
last_window = ""
last_save_time = time.time()

IGNORE_KEYWORDS = [
    "password",
    "login",
    "signin",
    "bank",
    "credential"
]

SPECIAL_KEYS = {
    "space": " ",
    "enter": "\n",
    "tab": "\t"
}

# =========================
# DATABASE
# =========================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            window TEXT,
            text TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_log(window, text):
    if not text.strip():
        return

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute(
        "INSERT INTO logs (timestamp, window, text) VALUES (?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), window, text)
    )

    conn.commit()
    conn.close()

    print(f"[SAVED] {window}: {text[:50]}")

# =========================
# WINDOW
# =========================
def get_active_window():
    try:
        window = gw.getActiveWindow()
        if window:
            return window.title
    except:
        pass
    return "Unknown"

def should_ignore_window(title):
    title = title.lower()
    return any(k in title for k in IGNORE_KEYWORDS)

# =========================
# KEY HANDLER
# =========================
def on_key(event):
    global current_text, last_window, last_save_time, paused

    if paused:
        return

    window = get_active_window()

    if should_ignore_window(window):
        return

    if window != last_window and current_text.strip():
        save_log(last_window, current_text)
        current_text = ""

    last_window = window

    key = event.name

    if key in ["shift", "ctrl", "alt", "windows", "caps lock", "esc"]:
        return

    if key == "backspace":
        current_text = current_text[:-1]
        return

    if key in SPECIAL_KEYS:
        current_text += SPECIAL_KEYS[key]
        return

    if len(key) == 1:
        current_text += key

    if time.time() - last_save_time > 20:
        if current_text.strip():
            save_log(window, current_text)
            current_text = ""
            last_save_time = time.time()

# =========================
# HOTKEYS
# =========================
def toggle_pause():
    global paused
    paused = not paused
    print("[PAUSED]" if paused else "[RESUMED]")

keyboard.add_hotkey("ctrl+shift+p", toggle_pause)

# =========================
# SEARCH UI
# =========================
def open_search():
    root = tk.Tk()
    root.title("Typing History Search")
    root.geometry("900x600")

    frame = ttk.Frame(root, padding=10)
    frame.pack(fill="both", expand=True)

    search_var = tk.StringVar()

    entry = ttk.Entry(frame, textvariable=search_var, font=("Arial", 14))
    entry.pack(fill="x")

    box = tk.Text(frame)
    box.pack(fill="both", expand=True)

    def search(*args):
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        c.execute(
            "SELECT timestamp, window, text FROM logs WHERE text LIKE ? ORDER BY id DESC LIMIT 100",
            (f"%{search_var.get()}%",)
        )

        rows = c.fetchall()
        conn.close()

        box.delete("1.0", tk.END)

        for r in rows:
            box.insert(tk.END, f"[{r[0]}]\n{r[1]}\n{r[2]}\n")
            box.insert(tk.END, "-" * 50 + "\n")

    search_var.trace_add("write", search)

    root.mainloop()

keyboard.add_hotkey("ctrl+shift+f", lambda: threading.Thread(target=open_search).start())

# =========================
# MAIN
# =========================
print("Typing Logger Running...")
print("Ctrl+Shift+P = Pause")
print("Ctrl+Shift+F = Search")

init_db()
keyboard.on_press(on_key)
keyboard.wait()