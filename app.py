import cv2
import threading
import time
import random
import numpy as np
import sys
from flask import Flask, Response, render_template_string, jsonify

# ===============================
# DEBUGGING & CONFIGURATION
# ===============================
VIDEO_SOURCES = {
    "North": "traffic_north.mp4",
    "South": "traffic_south.mp4",
    "East": "traffic_east.mp4",
    "West": "traffic_west.mp4"
}

class TrafficSystem:
    def __init__(self):
        print("[DEBUG] Initializing Traffic System...")
        self.cams = {}
        self.status = {
            "green_road": "North",
            "vehicle_coordinates": {name: [] for name in VIDEO_SOURCES}
        }
        self.roads = list(VIDEO_SOURCES.keys())
        
        for name, path in VIDEO_SOURCES.items():
            cap = cv2.VideoCapture(path)
            if not cap.isOpened():
                print(f"[!] WARNING: Video file '{path}' NOT FOUND for {name}. Using dummy feed.")
                self.cams[name] = None
            else:
                print(f"[OK] Connected to video source: {path}")
                self.cams[name] = cap

    def run_simulation(self):
        print("[DEBUG] Background Simulation Thread Started.")
        idx = 0
        while True:
            self.status["green_road"] = self.roads[idx]
            for name in self.roads:
                self.status["vehicle_coordinates"][name] = [
                    (random.randint(50, 350), random.randint(50, 250)) 
                    for _ in range(random.randint(2, 6))
                ]
            idx = (idx + 1) % len(self.roads)
            time.sleep(5)

traffic_manager = TrafficSystem()

# ===============================
# FLASK WEB SERVER
# ===============================
app = Flask(__name__)

@app.route('/')
def index():
    print("[DEBUG] User accessed Homepage (/)")
    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Debug Mode: Traffic AI</title>
        <style>
            body { background: #111; color: #0f0; font-family: monospace; text-align: center; }
            .monitor { border: 5px solid #333; display: inline-block; margin-top: 20px; }
            .status { color: white; background: #222; padding: 10px; display: inline-block; }
        </style>
    </head>
    <body>
        <h1>DEBUG MONITOR: ACTIVE</h1>
        <div class="monitor">
            <img src="{{ url_for('video_feed') }}" style="width: 800px; background: #000;" />
        </div>
        <br><br>
        <div class="status">
            Signal: <span id="sig">--</span> | Check Terminal for Logs
        </div>
        <script>
            setInterval(async () => {
                try {
                    const res = await fetch('/traffic_info');
                    const data = await res.json();
                    document.getElementById('sig').innerText = data.green_road;
                } catch(e) { console.error("Server unreachable"); }
            }, 1000);
        </script>
    </body>
    </html>
    """)

@app.route('/traffic_info')
def traffic_info():
    return jsonify(traffic_manager.status)

def generate_frames():
    print("[DEBUG] Video Stream Request Received. Starting Frame Generation...")
    while True:
        frames = []
        for name in traffic_manager.roads:
            cap = traffic_manager.cams[name]
            ret, frame = (False, None)
            
            if cap:
                ret, frame = cap.read()
                if not ret:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = cap.read()

            if not ret or frame is None:
                frame = np.zeros((300, 400, 3), dtype=np.uint8)
                cv2.putText(frame, f"NO VIDEO: {name}", (50, 150), 2, 0.7, (0,0,255), 2)
            else:
                frame = cv2.resize(frame, (400, 300))

            # Draw UI
            is_green = (name == traffic_manager.status["green_road"])
            cv2.rectangle(frame, (0,0), (130, 40), (0,0,0), -1)
            cv2.putText(frame, f"{name}: {'GO' if is_green else 'STOP'}", (10, 25), 2, 0.6, (0,255,0) if is_green else (0,0,255), 2)
            frames.append(frame)

        # Build Grid
        top = np.hstack([frames[0], frames[1]])
        bottom = np.hstack([frames[2], frames[3]])
        combined = np.vstack([top, bottom])

        _, buffer = cv2.imencode('.jpg', combined)
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    print("\n" + "="*50)
    print("STEP 1: Starting Background Simulation...")
    daemon = threading.Thread(target=traffic_manager.run_simulation, daemon=True)
    daemon.start()
    
    print("STEP 2: Launching Flask Server...")
    print("ACTION: Open your browser and go to: http://127.0.0.1:5000")
    print("="*50 + "\n")
    
    try:
        # We set use_reloader=False to prevent the thread from starting twice
        app.run(host="0.0.0.0", port=5000, debug=True, threaded=True, use_reloader=False)
    except Exception as e:
        print(f"[CRITICAL ERROR] Could not start server: {e}")
