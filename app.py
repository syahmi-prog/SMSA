#app.py
from flask import Flask, render_template, request, jsonify, redirect, url_for
from datetime import datetime, timedelta
import random

app = Flask(__name__)

# Latest live telemetry from ESP32
latest_telemetry = {
    "bpm": 0, "temperature": 0.0, "humidity": 0.0,
    "soundPeak": 0, "soundDb": 0, "state": "Waiting for data...", "updatedAt": None
}

history = []
MAX_HISTORY_POINTS = 2000

def estimate_db_from_sound_peak(sound_peak):
    try: sound_peak = int(sound_peak)
    except (TypeError, ValueError): sound_peak = 0
    return round(35 + (max(0, min(sound_peak, 4095)) / 4095) * 75)

def add_history_point(data):
    point = {
        "timestamp": datetime.now().isoformat(),
        "bpm": int(data.get("bpm", 0)),
        "temperature": float(data.get("temperature", 0.0)),
        "humidity": float(data.get("humidity", 0.0)),
        "soundDb": int(data.get("soundDb", estimate_db_from_sound_peak(data.get("soundPeak", 0)))),
        "state": data.get("state", "Unknown")
    }
    history.append(point)
    if len(history) > MAX_HISTORY_POINTS: del history[:len(history) - MAX_HISTORY_POINTS]

# --- PAGES ---
@app.route("/")
def login(): return render_template("login.html")

@app.route("/home")
def home(): return render_template("home.html")

@app.route("/profile")
def profile(): return render_template("profile.html")

@app.route("/logout")
def logout(): return redirect(url_for("login"))

# --- APIS ---
@app.route("/api/telemetry", methods=["POST"])
def receive_telemetry():
    global latest_telemetry
    data = request.get_json(silent=True)
    if not data: return jsonify({"error": "Invalid JSON data"}), 400

    sound_peak = data.get("soundPeak", 0)
    latest_telemetry = {
        "bpm": int(data.get("bpm", 0)),
        "temperature": float(data.get("temperature", 0.0)),
        "humidity": float(data.get("humidity", 0.0)),
        "soundPeak": int(sound_peak),
        "soundDb": int(estimate_db_from_sound_peak(sound_peak)),
        "state": data.get("state", "Unknown"),
        "updatedAt": datetime.now().isoformat()
    }
    add_history_point(latest_telemetry)
    print("Received telemetry:", latest_telemetry)
    return jsonify({"message": "Telemetry received", "data": latest_telemetry}), 200

@app.route("/api/latest_data", methods=["GET"])
def get_latest_data():
    # Demo mode removed. Will only send real ESP32 data.
    return jsonify(latest_telemetry)

@app.route("/api/history", methods=["GET"])
def get_history():
    selected_range = request.args.get("range", "minutes")
    now = datetime.now()
    if selected_range == "days": cutoff = now - timedelta(days=7)
    elif selected_range == "hours": cutoff = now - timedelta(hours=24)
    else: cutoff = now - timedelta(minutes=60)

    filtered = [item for item in history if datetime.fromisoformat(item["timestamp"]) >= cutoff]
    if not filtered: filtered = generate_demo_history(selected_range)
    return jsonify(filtered)

# --- DEMO DATA GENERATORS (Used only if ESP32 is off) ---
def generate_demo_point():
    bpm = random.randint(72, 135)
    state = "Stressed" if bpm > 120 else random.choice(["Active", "Anxious"]) if bpm > 100 else "Relaxed"
    return { "bpm": bpm, "temperature": round(random.uniform(24, 34), 1), "humidity": round(random.uniform(45, 86), 1), "soundPeak": 0, "soundDb": random.randint(38, 91), "state": state, "updatedAt": datetime.now().isoformat() }

def generate_demo_history(selected_range):
    now = datetime.now()
    points = []
    count, step = (7, timedelta(days=1)) if selected_range == "days" else (24, timedelta(hours=1)) if selected_range == "hours" else (30, timedelta(minutes=2))
    start = now - (step * count)
    for i in range(count):
        points.append({ "timestamp": (start + (step * i)).isoformat(), "bpm": random.randint(70, 135), "temperature": round(random.uniform(24, 34), 1), "humidity": round(random.uniform(45, 86), 1), "soundDb": random.randint(38, 91), "state": random.choice(["Relaxed", "Active", "Anxious", "Stressed"]) })
    return points

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)