from flask import Flask, Response, render_template_string
import cv2
import time
import traffic_data_generator as td

# ===============================
# START TRAFFIC DATA GENERATOR
# ===============================
td.start_traffic_generator()  # starts the background thread

# ===============================
# FLASK APP SETUP
# ===============================
app = Flask(__name__)

# HTML template to display video and info
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Smart Traffic Controller</title>
</head>
<body>
    <h1>Smart Traffic Controller Dashboard</h1>
    <div>
        <img src="{{ url_for('video_feed') }}" width="960" />
    </div>
    <div>
        <h2>Traffic Info:</h2>
        <pre id="traffic-info">{{ traffic_info }}</pre>
    </div>
    <script>
        // Refresh traffic info every 1 second
        setInterval(async () => {
            const response = await fetch("/traffic_info");
            const data = await response.text();
            document.getElementById("traffic-info").innerText = data;
        }, 1000);
    </script>
</body>
</html>
"""

# ===============================
# ROUTES
# ===============================
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, traffic_info=str(td.get_current_traffic_status()))

# Route to get current traffic info as JSON/text
@app.route('/traffic_info')
def traffic_info():
    return str(td.get_current_traffic_status())

# ===============================
# VIDEO STREAM GENERATOR
# ===============================
def generate_video():
    while True:
        # Merge frames from all cameras side by side for display
        frames = []
        for cam_name, cap in td.cams.items():
            if cap is None:
                continue
            ret, frame = cap.read()
            if not ret:
                continue

            # Draw vehicle positions
            for cx, cy in td.get_current_traffic_status()["vehicle_coordinates"].get(cam_name, []):
                cv2.circle(frame, (cx, cy), 6, (0, 0, 255), -1)

            # Draw traffic light text for this camera
            green_road = td.get_current_traffic_status()["green_road"]
            if cam_name.startswith(green_road):
                color = (0, 255, 0)
            else:
                color = (0, 0, 255)
            cv2.putText(frame, f"{cam_name} - {'GREEN' if cam_name.startswith(green_road) else 'RED'}",
                        (10,30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

            frames.append(frame)

        if not frames:
            continue

        # Stack frames vertically
        output_frame = cv2.vconcat(frames)

        # Encode as JPEG
        ret, jpeg = cv2.imencode('.jpg', output_frame)
        if not ret:
            continue

        # Yield as multipart response
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')

# Video feed route
@app.route('/video_feed')
def video_feed():
    return Response(generate_video(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

# ===============================
# RUN FLASK APP
# ===============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
