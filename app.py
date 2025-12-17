from flask import Flask, Response, render_template_string, jsonify
import cv2
import time
import traffic_data_generator as td

# Initialize background generator
td.start_traffic_generator()

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Smart Traffic Control Center</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #121212; color: #e0e0e0; margin: 0; padding: 20px; }
        .dashboard { display: flex; flex-direction: column; align-items: center; }
        .video-feed { border: 5px solid #333; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.7); }
        .status-box { margin-top: 20px; padding: 20px; background: #1e1e1e; border-left: 5px solid #00ff00; width: 80%; border-radius: 4px; }
        h1 { color: #00d4ff; text-transform: uppercase; letter-spacing: 2px; }
        pre { color: #00ff00; font-size: 1.1em; }
    </style>
</head>
<body>
    <div class="dashboard">
        <h1>🛰️ AI Traffic Control System</h1>
        <div class="video-feed">
            <img src="{{ url_for('video_feed') }}" width="800" />
        </div>
        <div class="status-box">
            <h3>System Telemetry:</h3>
            <pre id="info">Initializing data link...</pre>
        </div>
    </div>
    <script>
        setInterval(async () => {
            const res = await fetch('/traffic_info');
            const data = await res.json();
            document.getElementById('info').innerText = 
                `Current Green Signal: ${data.green_road}\\nDetecting Vehicles in: ${Object.keys(data.vehicle_coordinates).join(', ')}`;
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
    return jsonify(td.get_current_traffic_status())

def generate_video():
    while True:
        status = td.get_current_traffic_status()
        current_green = status["green_road"]
        frames = []

        for name, cap in td.cams.items():
            ret, frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0) # Loop video
                continue
            
            frame = cv2.resize(frame, (400, 300))
            
            # Draw AI Detections
            for (x, y) in status["vehicle_coordinates"].get(name, []):
                cv2.circle(frame, (x, y), 5, (0, 255, 255), -1)

            # Draw UI Overlay
            color = (0, 255, 0) if name == current_green else (0, 0, 255)
            text = "GO" if name == current_green else "STOP"
            cv2.rectangle(frame, (0,0), (120, 40), (0,0,0), -1)
            cv2.putText(frame, f"{name}: {text}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            frames.append(frame)

        if len(frames) >= 2:
            # Stacking 4 videos in a 2x2 grid
            row1 = cv2.hconcat([frames[0], frames[1]])
            row2 = cv2.hconcat([frames[2], frames[3]])
            canvas = cv2.vconcat([row1, row2])
        else:
            continue

        _, buffer = cv2.imencode('.jpg', canvas)
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/video_feed')
def video_feed():
    return Response(generate_video(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
