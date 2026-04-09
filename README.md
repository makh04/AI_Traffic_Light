

# 🚦 Smart Traffic Control System (YOLOv8)

An intelligent traffic signal control system that uses **computer vision and AI** to dynamically adjust traffic lights based on real-time vehicle density.

---

## 📌 Features

* 🚗 Detects vehicles using YOLOv8 (`car`, `truck`, `bus`, `motorcycle`)
* 📹 Supports multiple camera inputs (A1, A2, B1, B2)
* 🔁 Continuous video loop for simulation
* 🧠 Adaptive signal timing based on traffic density
* 🧵 Multi-threaded traffic controller
* 📊 Real-time traffic data sharing
* 🔌 Easy integration with APIs / dashboards

---

## 🧠 How It Works

### 1. Video Input

Two roads are monitored:

* **Road A** → A1, A2
* **Road B** → B1, B2

---

### 2. Vehicle Detection

Each frame is processed using YOLOv8:

```python
results = model(frame, conf=0.15)
```

---

### 3. Traffic Density Calculation

Vehicle counts are summed per road:

```python
roadA = count_road(["A1", "A2"])
roadB = count_road(["B1", "B2"])
```

---

### 4. Dynamic Signal Control

Green time is calculated as:

```text
green_time = 10 + (vehicle_count × 2)
```

Constraints:

* Minimum: `10 sec`
* Maximum: `60 sec`

---

### 5. Signal Phases

```text
GREEN → YELLOW → SWITCH → GREEN
```

* Yellow duration: `5 seconds`

---

## 📂 Project Structure

```
.
├── main.py
├── A1.mp4
├── A2.mp4
├── B1.mp4
├── B2.mp4
└── yolov8s.pt
```

---

## ⚙️ Installation

Install dependencies:

```bash
pip install ultralytics opencv-python
```

---

## 🚀 Usage

Run the project:

```bash
python main.py
```

---

## 📊 Example Output

```python
{
  "green_road": "A",
  "green_time": 30,
  "vehicles_road_A": 5,
  "vehicles_road_B": 8,
  "vehicle_coordinates": {
    "A1": [(x, y)],
    "A2": [(x, y)]
  }
}
```

---

## 🔧 Configuration

### Change Model

```python
model = YOLO("yolov8s.pt")
```

Options:

* `yolov8n.pt` → faster
* `yolov8m.pt` → more accurate

---

### Adjust Detection Confidence

```python
conf=0.15
```

* Lower = more detections
* Higher = more accurate detections

---

### Signal Timing Settings

```python
MIN_GREEN = 10
MAX_GREEN = 60
DEFAULT_GREEN = 30
YELLOW_TIME = 5
```

---

## 📡 API / Integration

Access real-time traffic data:

```python
get_current_traffic_status()
```

---

## 🧵 Multithreading

Traffic controller runs in background:

```python
start_traffic_generator()
```

---

## ⚠️ Limitations

* Uses recorded video (not live CCTV)
* CPU-based (no GPU acceleration)
* No object tracking (frame-based detection)
* Assumes equal camera coverage

---

## 🔮 Future Improvements

* 🚀 GPU (CUDA) support
* 🎯 Vehicle tracking (DeepSORT / ByteTrack)
* 🌐 Web dashboard
* 📈 Traffic prediction AI
* 🚦 Real-world signal hardware integration

---

## 👨‍💻 Author

Smart Traffic System Prototype using **YOLOv8 + OpenCV**

---

## ⭐ Contribute

Feel free to fork, improve, and submit pull requests!

## 🔗 Learn More About the Author

Interested in more AI and automation projects?  
Check out the author’s work here:  
👉 https://pikavoice.com
