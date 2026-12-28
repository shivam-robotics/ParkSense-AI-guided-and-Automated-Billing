# ParkSense: Real-Time Smart Parking Vision, ANPR & Automated Billing

**ParkSense** is an end-to-end computer vision parking management system that turns a single overhead `1920x1080` camera feed into real-time bay occupancy (`S1`–`S8`), persistent vehicle tracking, multi-angle license plate recognition (ANPR), nearest-slot guidance, dynamic surge pricing, vehicle lookup, and automated exit billing.

---

## System Overview & Dataflow

Instead of expensive per-bay sensors or multi-gate cameras, ParkSense processes a single elevated camera stream through three decoupled modules:

```text
[Overhead 1080p Camera]
        │
        ▼
1. Vision & Tracking (vision/)      ──► YOLO26n + custom ByteTrack -> [{"track_id", "box"}]
        │
        ▼
2. Geometry & ANPR (pipeline/)      ──► ArUco Homography (900x600) + Slots S1-S8 + 4-Angle RapidOCR
        │
        ▼
3. Backend & Live UI (ParkSense/)   ──► FastAPI + SQLite + Dynamic Pricing + Live Dashboard
```

### Core Capabilities
- **Real-Time Multi-Object Tracking:** Detects and tracks up to 8 vehicles simultaneously at **36.4 FPS** on Apple M2 CPU without requiring a discrete GPU at runtime.
- **Perspective Rectification:** Uses corner `DICT_4X4_50` ArUco markers (`IDs 0–3`) to map tilted camera views onto a flat `900 x 600 px` coordinate plane (`10 px = 1 cm`).
- **Orientation-Invariant Plate OCR:** Crops full-resolution vehicle boxes and runs 4-angle (`0°`, `90°`, `180°`, `270°`) OCR with Indian plate regex validation and temporal majority voting per `track_id`.
- **Smart Lot Operations:** Assigns the nearest free bay upon entry, scales hourly pricing dynamically with occupancy, supports plate-based *Find My Car* lookup, and computes exit bills automatically.

---

## My Contributions — Computer Vision & Tracking (`vision/`)

**Role:** Team Leader & Computer Vision Engineer (**Shivam Solanki**)

I owned the physical testbed design, dataset pipeline, neural network training, custom tracker tuning, and real-time inference module (`vision/`):

### 1. Physical Testbed & Dataset Engineering
- Designed a `90 x 60 cm` scaled 8-bay lot (`S1`–`S8`, central transit lane, `ENTRY`/`EXIT` zones, corner `DICT_4X4_50` fiducials) and 8 top-view vehicles (`14 x 7 cm`) fitted with plain-zero Arial Bold plates (`6.0 x 1.8 cm`) to prevent `0`/`8` and `26`/`G` OCR confusion.
- Streamed `1920 x 1080` (`30 FPS`) overhead video via USB (`scrcpy` + OBS Virtual Camera), sampled **285 diverse landscape frames** (`vision/extract_frames.py`), and manually annotated a single `car` class in Roboflow—including `Null` background frames (empty lines/markers) and partial border crossings while excluding hands.
- Expanded the dataset to **683 images** (`598` Train / `57` Valid / `28` Test) with `640 x 640` resizing, Brightness (`±15%`), and Blur (`up to 1.5 px`) augmentations.

### 2. `YOLO26n` Training & Validation
- Fine-tuned Ultralytics **`YOLO26n`** for 50 epochs (`imgsz=640`, `batch=1`, `5.5 MB` `best.pt`, `5.4 GFLOPs`) on a Tesla T4 GPU.
- **Validation Metrics (`43` images / `199` car instances):**
  - **mAP@0.5:** `0.974` (`97.4%`)
  - **mAP@0.5:0.95:** `0.925` (`92.5%`)
  - **Precision (`Box P`):** `0.985` (`98.5%`)
  - **Recall (`R`):** `0.989` (`98.9%`)
  - **F1-Score:** `0.987`

### 3. Custom ByteTrack Tuning & Occlusion Deduplication (`vision/detect.py`)
- Built `vision/detect.py` exposing `detect(frame, conf=0.45)` and `reset_tracker()`, returning clamped original-resolution coordinates `[{"track_id": int, "box": [x1, y1, x2, y2]}]` so downstream OCR crops sharp `1920 x 1080` plates.
- Solved split-ID glitches caused when a hand passes across the middle of a parked car by pairing `vision/bytetrack_parksense.yaml` (`track_buffer: 60`, `new_track_thresh: 0.65`, `track_high_thresh: 0.5`, `track_low_thresh: 0.1`) with an ascending-ID deduplication filter (`IoU > 0.35` or center-point containment) that preserves the older `track_id`.
- Benchmarked end-to-end live detection and tracking at **36.4 FPS** (`~27.5 ms/frame`) on a MacBook Air M2.

---

## Repository Structure

```text
ParkSense/
├── vision/                      # Person 1: YOLO26n weights, ByteTrack config & detect() API
│   ├── best.pt                  # Fine-tuned YOLO26n checkpoint (5.5 MB)
│   ├── detect.py                # Real-time detection, tracking & IoU deduplication
│   ├── bytetrack_parksense.yaml # Custom ByteTrack thresholds for tabletop occlusion stability
│   └── extract_frames.py        # Uniform video frame sampler for dataset creation
├── pipeline/                    # Person 2: ArUco homography, slot mapping & 4-angle OCR
│   ├── main.py                  # Live camera / sample image runner posting events to API
│   ├── warp.py                  # Corner ArUco detection & 900x600 perspective transform
│   ├── slots.py                 # Polygon containment checks for bays S1-S8
│   ├── plates.py & plate_fix.py # Multi-angle RapidOCR & temporal majority voting
│   └── smoothing.py             # Multi-frame occupancy debounce filter
├── ParkSense/                   # Person 3: FastAPI backend, SQLite DB & web dashboard
│   ├── backend/app.py           # REST endpoints (/entry, /event, /slots, /find, /bill)
│   ├── frontend/                # Live operator & visitor web dashboard
│   └── requirements.txt         # Backend dependencies
└── assets/                      # Printable banner, vehicles & architecture diagrams
```

---

## Quickstart (Local Setup — Python 3.10–3.12)

### 1. Create Virtual Environment & Install Dependencies
```bash
python3.12 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r ParkSense/requirements.txt
pip install requests opencv-python numpy pillow rapidocr-onnxruntime ultralytics lapx
```

### 2. Start the Backend & Dashboard (Terminal 1)
```bash
cd ParkSense
uvicorn backend.app:app --host 127.0.0.1 --port 8001
```
Open `http://127.0.0.1:8001/dashboard/` in your browser (`http://127.0.0.1:8001/docs` for Swagger API docs).

### 3. Run the Vision + OCR Pipeline (Terminal 2)
```bash
cd pipeline
export PYTHONPATH="$(pwd)/..:$(pwd)/../vision"   # Windows PowerShell: $env:PYTHONPATH="..\;..\vision"
python main.py 48006.jpg --api=http://127.0.0.1:8001 --noshow
```
To run on a live USB/OBS camera feed, replace `48006.jpg` with your camera index (`0` or `1`).

---

## Team & Acknowledgements

Developed as part of **SIP 30050 — Real-Time Object Detection with YOLO** under the guidance of **Dr. Neeraj Mishra**:

- **Shivam Solanki** — *Team Leader & Vision Engineer*: Dataset curation, Roboflow annotation/augmentation, `YOLO26n` training (`best.pt`), custom ByteTrack configuration, `vision/detect.py`, and system benchmarking.
- **Nitisha Solanki** — *Geometry & OCR Pipeline*: Corner ArUco homography rectification (`900 x 600 px`), slot polygon mapping (`S1`–`S8`), temporal occupancy smoothing, and 4-angle `RapidOCR` plate voting (`pipeline/`).
- **Princi Verma** — *Backend & Web Dashboard*: FastAPI REST APIs, SQLite persistence, nearest-slot allocation, dynamic surge pricing, vehicle lookup, exit billing, and live web UI (`ParkSense/`).