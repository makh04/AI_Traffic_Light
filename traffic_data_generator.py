from ultralytics import YOLO
import cv2
import time
import threading

# ===============================
# GLOBAL VARIABLES
# ===============================
vehicle_classes = ["car", "truck", "bus", "motorcycle"]
last_detections = {}  # store latest coordinates per camera

# Traffic status dictionary to share with File2
traffic_status = {
    "green_road": "A",
    "green_time": 30,
    "vehicles_road_A": 0,
    "vehicles_road_B": 0,
    "vehicle_coordinates": {}  # per camera
}

# ===============================
# LOAD MODEL
# ===============================
print("[INFO] Loading YOLOv8 model...")
model = YOLO("yolov8s.pt")  # Replace with yolov8n.pt if you want faster

# ===============================
# LOAD CAMERAS
# ===============================
def load_cam(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print(f"[WARNING] Cannot open {path}")
        return None
    return cap

cams = {
    "A1": load_cam("A1.mp4"),
    "A2": load_cam("A2.mp4"),
    "B1": load_cam("B1.mp4"),
    "B2": load_cam("B2.mp4")
}

for cam_name in cams.keys():
    last_detections[cam_name] = []

# ===============================
# DETECTION FUNCTION
# ===============================
def detect_vehicles(frame, cam_name):
    results = model(frame, conf=0.15, imgsz=640, device="cpu", verbose=False)
    coords = []

    for r in results:
        if r.boxes is None:
            continue
        for box in r.boxes:
            label = model.names[int(box.cls[0])]
            if label in vehicle_classes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                coords.append((cx, cy))

    last_detections[cam_name] = coords
    traffic_status["vehicle_coordinates"][cam_name] = coords
    return len(coords)

# ===============================
# COUNT VEHICLES ON ROAD (Updated for Infinite Loop)
# ===============================
def count_road(cam_list):
    total = 0
    for cam_name in cam_list:
        cap = cams.get(cam_name)
        if cap is None:
            continue
            
        ret, frame = cap.read()
        
        #Loop
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = cap.read()
            if not ret: 
                continue

        total += detect_vehicles(frame, cam_name)
    return total

# ===============================
# TRAFFIC CONTROLLER LOOP
# ===============================
def traffic_controller_loop():
    # Signal parameters
    MIN_GREEN = 10
    MAX_GREEN = 60
    DEFAULT_GREEN = 30
    YELLOW_TIME = 5

    current_green = "A"
    phase = "GREEN"
    phase_start = time.time()
    green_duration = DEFAULT_GREEN

    while True:
        now = time.time()
        elapsed = now - phase_start

        # Count vehicles per road
        roadA = count_road(["A1", "A2"])
        roadB = count_road(["B1", "B2"])

        # Update traffic status
        traffic_status["vehicles_road_A"] = roadA
        traffic_status["vehicles_road_B"] = roadB

        # GREEN → YELLOW
        if phase == "GREEN" and elapsed >= green_duration:
            phase = "YELLOW"
            phase_start = time.time()

        # YELLOW → NEXT GREEN
        elif phase == "YELLOW" and elapsed >= YELLOW_TIME:
            if current_green == "A":
                next_green = "B"
                green_duration = min(MAX_GREEN, max(MIN_GREEN, 10 + roadB * 2))
            else:
                next_green = "A"
                green_duration = min(MAX_GREEN, max(MIN_GREEN, 10 + roadA * 2))

            current_green = next_green
            phase = "GREEN"
            phase_start = time.time()

            # Update traffic_status
            traffic_status["green_road"] = current_green
            traffic_status["green_time"] = green_duration

        time.sleep(1)  # Update every second

# ===============================
# START THREAD TO RUN CONTROLLER
# ===============================
def start_traffic_generator():
    t = threading.Thread(target=traffic_controller_loop, daemon=True)
    t.start()

# ===============================
# FUNCTION TO ACCESS CURRENT DATA
# ===============================
def get_current_traffic_status():
    return traffic_status

# ===============================
# TEST RUN
# ===============================
if __name__ == "__main__":
    print("[INFO] Starting traffic data generator...")
    start_traffic_generator()

    while True:
        # Print the current traffic status every second
        status = get_current_traffic_status()
        print(status)
        time.sleep(1)
