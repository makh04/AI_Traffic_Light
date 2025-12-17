import cv2
import threading
import time
import random
import numpy as np
from flask import Flask, Response, render_template_string, jsonify


# ===============================
# CONFIGURATION & SIMULATION LOGIC
# ===============================
# If you don't have these files yet, the code will show a "No Signal" screen
VIDEO_SOURCES = {
    "North": "traffic_north.mp4",
    "South": "traffic_south.mp4",
    "East": "traffic_east.mp4",
    "West": "traffic_west.mp4"
}

class TrafficSystem:
    def __init__(self):
        self.cams = {}
        self.status = {
            "green_road": "North",
            "vehicle_coordinates": {name: [] for name in VIDEO_SOURCES}
        }
        self.roads = list(VIDEO_SOURCES.keys())
        
        # Initialize Cameras
        for name, path in VIDEO_SOURCES.items():
            cap = cv2.VideoCapture(path)
            if not cap.isOpened():
                print(f"Warning: {path} not found. Using placeholder.")
                self.cams[name] = None
            else:
                self.cams[name] = cap

    def run_simulation(self):
        """Background thread to handle traffic light switching and fake AI detection."""
        idx = 0
        while True:
            self.status["green_road"] = self.roads[idx]
            # Simulate AI detection coordinates
            for name in self.roads:
                self.status["vehicle_coordinates"][name] = [
                    (random.randint(50, 350), random.randint(50, 250)) 
                    for _ in range(random.randint(2, 6))
                ]
            idx = (idx + 1) % len(self.roads)
            time.sleep(5) # Switch lights every 5 seconds

traffic_manager = TrafficSystem()

# ===============================
# FLASK WEB SERVER
# ===============================
app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Traffic Control</title>
    <style>
        body { background: #0f0f0f; color: #00ffcc; font-family: 'Courier New', monospace; text-align: center; margin: 0; }
        .grid-container { display: flex; flex-direction: column; align-items: center; padding: 20px; }
        .monitor { border: 10px solid #222; border-radius: 15px; box-shadow: 0 0 50px rgba(0, 255, 204, 0.2); }
        .stats { background: #1a1a1a; padding: 20px; margin-top: 20px; border-radius: 10px; width: 600px; text-align: left; border: 1px solid #333; }
        .green { color: #00ff00; font-weight: bold; }
    </style>
</head>
<body>
    <h1>SYSTEM STATUS: ACTIVE</h1>
    <div class="grid-container">
        <div class="monitor">
            <img src="{{ url_for('video_feed') }}" width="800" />
        </div>
        <div class="stats">
            <div>CURRENT GREEN SIGNAL: <span id="signal" class="green">--</span></div>
            <div id="telemetry">Waiting for data...</div>
        </div>
    </div>
    <script>
        setInterval(async () => {
            const res = await fetch('/traffic_info');
            const data = await res.json();
            document.getElementById('signal').innerText = data.green_road;
            document.getElementById('telemetry').innerText = "Detections: " + JSON.stringify(data.vehicle_coordinates[data.green_road].length) + " vehicles in active lane.";
        }, 1000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/traffic_info')
def traffic_info():
    return jsonify(traffic_manager.status)

def generate_frames():
    while True:
        frames = []
        for name in traffic_manager.roads:
            cap = traffic_manager.cams[name]
            ret, frame = (False, None)
            
            if cap:
                ret, frame = cap.read()
                if not ret: # Loop video
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = cap.read()

            # If no video file, create a "NO SIGNAL" placeholder
            if not ret or frame is None:
                frame = np.zeros((300, 400, 3), dtype=np.uint8)
                cv2.putText(frame, f"NO SIGNAL: {name}", (80, 150), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                frame = cv2.resize(frame, (400, 300))

            # Draw AI Simulation Dots
            for (x, y) in traffic_manager.status["vehicle_coordinates"][name]:
                cv2.circle(frame, (x, y), 5, (0, 255, 255), -1)

            # Draw Signal Overlay
            is_green = (name == traffic_manager.status["green_road"])
            color = (0, 255, 0) if is_green else (0, 0, 255)
            cv2.rectangle(frame, (5, 5), (150, 45), (0,0,0), -1)
            cv2.putText(frame, f"{name}: {'GO' if is_green else 'STOP'}", (15, 35), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            frames.append(frame)

        # Create 2x2 Grid
        top = np.hstack([frames[0], frames[1]])
        bottom = np.hstack([frames[2], frames[3]])
        combined = np.vstack([top, bottom])

        _, buffer = cv2.imencode('.jpg', combined)
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    # Start the simulation thread
    daemon = threading.Thread(target=traffic_manager.run_simulation, daemon=True)
    daemon.start()
    
    # Run Flask - Using threaded=True is vital for video streaming
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
