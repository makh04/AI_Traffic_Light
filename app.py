from flask import Flask, Response, render_template_string, jsonify
import cv2
import numpy as np
import traffic_data_generator  # This imports your exact code

app = Flask(__name__)

# Start your traffic generator thread
traffic_data_generator.start_traffic_generator()

# HTML Layout for the Dashboard
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Smart Traffic Controller</title>
    <style>
        body { background: #111; color: #00ff00; font-family: 'Courier New', monospace; text-align: center; }
        .monitor-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; width: 900px; margin: 20px auto; }
        .cam-frame { border: 3px solid #444; position: relative; }
        .cam-label { position: absolute; top: 5px; left: 5px; background: rgba(0,0,0,0.7); padding: 2px 10px; }
        .dashboard { background: #222; padding: 20px; width: 860px; margin: auto; border: 1px solid #00ff00; }
        .active { color: #fff; background: #c00; padding: 2px 10px; }
        .go { background: #008000; }
    </style>
</head>
<body>
    <h1>🛰️ AI TRAFFIC CONTROL CENTER - PORT 8000</h1>
    
    <div class="monitor-grid">
        <div class="cam-frame"><span class="cam-label">A1</span><img src="/video_feed/A1" width="100%"></div>
        <div class="cam-frame"><span class="cam-label">A2</span><img src="/video_feed/A2" width="100%"></div>
        <div class="cam-frame"><span class="cam-label">B1</span><span class="cam-label">B1</span><img src="/video_feed/B1" width="100%"></div>
        <div class="cam-frame"><span class="cam-label">B2</span><img src="/video_feed/B2" width="100%"></div>
    </div>

    <div class="dashboard">
        <h2>Live Telemetry</h2>
        <p>Current Green Road: <span id="green-road" class="active go">--</span> | Duration: <span id="timer">0</span>s</p>
        <p>Road A Count: <span id="cntA">0</span> | Road B Count: <span id="cntB">0</span></p>
    </div>

    <script>
        setInterval(async () => {
            const res = await fetch('/traffic_info');
            const data = await res.json();
            document.getElementById('green-road').innerText = "ROAD " + data.green_road;
            document.getElementById('timer').innerText = data.green_time;
            document.getElementById('cntA').innerText = data.vehicles_road_A;
            document.getElementById('cntB').innerText = data.vehicles_road_B;
            
            // Toggle color if B is green
            const label = document.getElementById('green-road');
            if(data.green_road === 'B') { label.style.background = '#008000'; } 
            else { label.style.background = '#008000'; }
        }, 1000);
    </script>
</body>
</html>
"""

def generate_stream(cam_name):
    """Grab frames and draw detections from the backend."""
    while True:
        # Access the camera from your backend.py dictionary
        cap = traffic_date_generator.cams.get(cam_name)
        if cap is None:
            continue

        ret, frame = cap.read()
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue

        # DRAW VEHICLES: Get coordinates from your backend.traffic_status
        status = traffic_data_generator.get_current_traffic_status()
        coords = status["vehicle_coordinates"].get(cam_name, [])
        
        for (cx, cy) in coords:
            cv2.circle(frame, (cx, cy), 6, (0, 255, 255), -1) # Yellow dots for cars
        
        # Signal Overlay
        is_green = cam_name.startswith(status["green_road"])
        color = (0, 255, 0) if is_green else (0, 0, 255)
        cv2.putText(frame, "SIGNAL: " + ("GO" if is_green else "STOP"), (20, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

        # Encode and Yield
        _, buffer = cv2.imencode('.jpg', frame)
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/traffic_info')
def traffic_info():
    return jsonify(traffic_data_generator.get_current_traffic_status())

@app.route('/video_feed/<cam_id>')
def video_feed(cam_id):
    return Response(generate_stream(cam_id), 
                    mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    # use_reloader=False prevents the "overrun" and double-loading of the YOLO model
    app.run(host="0.0.0.0", port=8000, threaded=True, use_reloader=False)
