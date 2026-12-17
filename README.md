# ParkSense – AI Smart Parking Management System

ParkSense is an AI-powered smart parking management system designed to automate vehicle detection, parking slot monitoring and occupancy management using computer vision and a web-based dashboard.

## Features

- AI-based vehicle detection using YOLO.
- Parking slot mapping and occupancy detection.
- Image processing using OpenCV.
- License plate processing.
- FastAPI backend integration.
- SQLite database for parking records.
- Interactive web dashboard.
- Sample image-based pipeline demonstration.

## Technology Stack

Python · YOLO · OpenCV · FastAPI · SQLite · HTML · CSS · JavaScript

## Project Structure

```text
ParkSense/
├── backend/
├── frontend/
├── pipeline/
├── vision/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── INSTALLATION_GUIDE.txt
```

## Team Contributions

- **Person 1:** Vehicle detection model and vision module.
- **Person 2:** Image-processing pipeline, parking slot mapping and number plate processing.
- **Person 3:** FastAPI backend, database integration and web dashboard.

## Running the Dashboard

From the project root:

```bash
python -m pip install -r requirements.txt
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
```

Open the dashboard:

`http://127.0.0.1:8001/dashboard/`

API documentation:

`http://127.0.0.1:8001/docs`

## Project Status

The integrated sample-image detection pipeline and dashboard have been tested. Physical camera operation and deployment compatibility should be verified on the target computer.

## Future Improvements

- Live camera integration.
- Improved vehicle and number plate recognition.
- Real-time parking availability updates.
- Cloud deployment and remote monitoring.

---

**ParkSense – Making Parking Smarter with AI.**