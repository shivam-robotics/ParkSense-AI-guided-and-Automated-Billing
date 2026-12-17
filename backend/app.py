from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
import asyncio
from pydantic import BaseModel
from pathlib import Path
from datetime import datetime, date
import json
import math
import os
import tempfile

from backend.database import get_connection, create_tables

app = FastAPI(title="ParkSense API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

BASE_DIR = Path(__file__).parent
SLOT_FILE = BASE_DIR / "slots.json"
FRONTEND_DIR = BASE_DIR.parent / "frontend"
BASE_RATE = 20
# Latest camera frame stored in memory
latest_camera_frame = None

class EntryRequest(BaseModel):
    plate: str
    track_id: str = "dashboard"


class EventRequest(BaseModel):
    plate: str = ""
    slot_id: str
    status: str


def load_slots():
    with open(SLOT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    for slot_id, slot in data.items():
        if slot_id.startswith("S"):
            slot.setdefault("occupied", False)
            slot.setdefault("plate", "")
    return data


def save_slots(data):
    with open(SLOT_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def parking_slots():
    slots = load_slots()
    return {key: value for key, value in slots.items() if key.startswith("S")}


def get_rate():
    all_slots = parking_slots()
    if not all_slots:
        return BASE_RATE
    occupied = sum(1 for slot in all_slots.values() if slot["occupied"])
    percentage = occupied / len(all_slots) * 100

    if percentage > 80:
        return BASE_RATE * 1.5
    if percentage >= 50:
        return BASE_RATE * 1.25
    return BASE_RATE


def save_occupancy():
    all_slots = parking_slots()
    occupied = sum(1 for slot in all_slots.values() if slot["occupied"])
    conn = get_connection()
    conn.execute(
        "INSERT INTO occupancy_log (time, occupied_slots) VALUES (?, ?)",
        (datetime.now().isoformat(), occupied)
    )
    conn.commit()
    conn.close()


def active_vehicle_for_plate(conn, plate):
    return conn.execute(
        """SELECT * FROM vehicles
           WHERE plate = ? AND exit_time IS NULL
           ORDER BY id DESC LIMIT 1""",
        (plate.upper(),)
    ).fetchone()


@app.on_event("startup")
def startup():
    create_tables()


@app.get("/")
def home():
    return {"message": "Welcome to ParkSense", "status": "Running"}


@app.get("/health")
def health():
    return {"project": "ParkSense", "status": "Working Successfully"}


@app.post("/entry")
def vehicle_entry(data: EntryRequest):
    plate = data.plate.strip().upper()
    if not plate:
        raise HTTPException(status_code=400, detail="Vehicle number is required")

    slots = load_slots()
    free_slots = [
        (slot_id, slot) for slot_id, slot in slots.items()
        if slot_id.startswith("S") and not slot["occupied"]
    ]
    if not free_slots:
        raise HTTPException(status_code=400, detail="Parking Full")

    conn = get_connection()
    if active_vehicle_for_plate(conn, plate):
        conn.close()
        raise HTTPException(status_code=409, detail="This vehicle is already parked")

    entry_point = slots["entry"]["point"]
    nearest_id, nearest_slot = min(
        free_slots,
        key=lambda item: math.dist(entry_point, item[1]["center"])
    )

    nearest_slot["occupied"] = True
    nearest_slot["plate"] = plate
    conn.execute(
        "INSERT INTO vehicles (plate, entry_time, slot) VALUES (?, ?, ?)",
        (plate, datetime.now().isoformat(), nearest_id)
    )
    conn.commit()
    conn.close()

    save_slots(slots)
    save_occupancy()
    return {
        "message": "Vehicle Entry Successful",
        "plate": plate,
        "assigned_slot": nearest_id
    }



@app.post("/event")
def vehicle_event(data: EventRequest):
    plate = (data.plate or "").strip().upper()
    slots = load_slots()
    slot = slots.get(data.slot_id)

    if not data.slot_id.startswith("S") or slot is None:
        raise HTTPException(status_code=404, detail="Slot not found")

    conn = get_connection()
    status = data.status.lower()

    if status == "parked":
        if slot["occupied"]:
            conn.close()
            return {"message": "Slot already occupied", "status": "occupied"}

        if plate:
            active = active_vehicle_for_plate(conn, plate)
            if not active:
                conn.execute(
                    "INSERT INTO vehicles (plate, entry_time, slot) VALUES (?, ?, ?)",
                    (plate, datetime.now().isoformat(), data.slot_id)
                )

        slot["occupied"] = True
        slot["plate"] = plate

    elif status == "left":
        if plate:
            active = active_vehicle_for_plate(conn, plate)
            if active:
                if active["slot"] != data.slot_id:
                    conn.close()
                    raise HTTPException(status_code=400, detail="Vehicle does not belong to this slot")

                conn.execute(
                    "UPDATE vehicles SET exit_time = ? WHERE id = ?",
                    (datetime.now().isoformat(), active["id"])
                )

        slot["occupied"] = False
        slot["plate"] = ""

    else:
        conn.close()
        raise HTTPException(status_code=400, detail="Status must be parked or left")

    conn.commit()
    conn.close()
    save_slots(slots)
    save_occupancy()

    return {
        "message": "Occupancy updated",
        "status": status,
        "slot": data.slot_id,
        "plate": plate or "Not recognised"
    }

@app.get("/slots")
def get_slots():
    slots = load_slots()
    result = []
    for slot_id, slot in slots.items():
        if slot_id.startswith("S"):
            result.append({
                "id": slot_id,
                "polygon": slot["polygon"],
                "center": slot["center"],
                "x": slot["center"][0],
                "y": slot["center"][1],
                "occupied": slot["occupied"],
                "plate": slot["plate"]
            })
    return result


@app.get("/vehicles")
def get_vehicles(status: str = "all", limit: int = 100):
    if status not in {"all", "active", "completed"}:
        raise HTTPException(status_code=400, detail="Status must be all, active or completed")
    limit = max(1, min(limit, 500))
    conn = get_connection()

    if status == "active":
        rows = conn.execute(
            """SELECT * FROM vehicles WHERE exit_time IS NULL
               ORDER BY id DESC LIMIT ?""", (limit,)
        ).fetchall()
    elif status == "completed":
        rows = conn.execute(
            """SELECT * FROM vehicles WHERE exit_time IS NOT NULL
               ORDER BY id DESC LIMIT ?""", (limit,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM vehicles ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

    conn.close()
    return [
        {
            "id": row["id"],
            "plate": row["plate"],
            "slot": row["slot"],
            "entry_time": row["entry_time"],
            "exit_time": row["exit_time"],
            "status": "Parked" if row["exit_time"] is None else "Exited"
        }
        for row in rows
    ]


@app.get("/summary")
def summary():
    all_slots = parking_slots()
    total = len(all_slots)
    occupied = sum(1 for slot in all_slots.values() if slot["occupied"])
    conn = get_connection()
    active = conn.execute(
        "SELECT COUNT(*) AS count FROM vehicles WHERE exit_time IS NULL"
    ).fetchone()["count"]
    today_prefix = date.today().isoformat()
    completed_today = conn.execute(
        """SELECT COUNT(*) AS count FROM vehicles
           WHERE exit_time IS NOT NULL AND substr(exit_time, 1, 10) = ?""",
        (today_prefix,)
    ).fetchone()["count"]
    conn.close()

    return {
        "total_slots": total,
        "occupied_slots": occupied,
        "available_slots": total - occupied,
        "active_vehicles": active,
        "completed_exits_today": completed_today,
        "current_rate": get_rate(),
        "occupancy_percent": round((occupied / total) * 100, 1) if total else 0
    }


@app.get("/pricing")
def pricing():
    return {
        "base_rate": BASE_RATE,
        "current_rate": get_rate(),
        "unit": "rupees per parking hour",
        "demo_mode": "1 real minute = 1 parking hour"
    }


@app.get("/find")
def find_car(plate: str):
    conn = get_connection()
    vehicle = active_vehicle_for_plate(conn, plate.strip())
    conn.close()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return {
        "plate": vehicle["plate"],
        "slot": vehicle["slot"],
        "entry_time": vehicle["entry_time"]
    }


@app.get("/bill")
def get_bill(plate: str):
    conn = get_connection()
    vehicle = conn.execute(
        """SELECT * FROM vehicles WHERE plate = ?
           ORDER BY id DESC LIMIT 1""",
        (plate.strip().upper(),)
    ).fetchone()
    conn.close()

    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    entry = datetime.fromisoformat(vehicle["entry_time"])
    exit_time = datetime.fromisoformat(vehicle["exit_time"]) if vehicle["exit_time"] else datetime.now()
    minutes = max(1, math.ceil((exit_time - entry).total_seconds() / 60))
    rate = get_rate()

    return {
        "plate": vehicle["plate"],
        "slot": vehicle["slot"],
        "parking_hours_demo": minutes,
        "rate_per_hour": rate,
        "total_bill": round(minutes * rate, 2),
        "note": "Demo: 1 real minute = 1 parking hour"
    }


@app.get("/forecast")
def forecast():
    conn = get_connection()
    rows = conn.execute(
        "SELECT occupied_slots FROM occupancy_log ORDER BY id DESC LIMIT 5"
    ).fetchall()
    conn.close()
    average = sum(row["occupied_slots"] for row in rows) / len(rows) if rows else 0
    return {
        "forecast_30_minutes": round(average),
        "forecast_60_minutes": round(average),
        "label": "Moving average estimate"
    }

@app.post("/camera/frame")
async def receive_camera_frame(request: Request):
    global latest_camera_frame

    frame = await request.body()

    if not frame:
        raise HTTPException(status_code=400, detail="Empty camera frame")

    if len(frame) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Frame too large")

    latest_camera_frame = frame
    return {"status": "Camera frame received"}


async def camera_stream():
    last_frame = None

    while True:
        frame = latest_camera_frame

        if frame is not None and frame is not last_frame:
            last_frame = frame
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame
                + b"\r\n"
            )

        await asyncio.sleep(0.05)


@app.get("/camera/stream")
async def stream_camera():
    return StreamingResponse(
        camera_stream(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/camera/status")
def camera_status():
    return {"connected": latest_camera_frame is not None}


DEMO_PIPELINE_DIR = Path(r"C:\Users\hp\Downloads\pipeline\pipeline")
DEMO_VISION_DIR = Path(r"C:\Users\hp\Downloads\vision_handoff\vision")


@app.post("/demo/process")
async def process_demo_image(request: Request):
    image_data = await request.body()

    if not image_data:
        raise HTTPException(status_code=400, detail="No image uploaded")

    if len(image_data) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large")

    filename = request.query_params.get("filename", "demo.jpg")
    suffix = Path(filename).suffix.lower()

    if suffix not in (".jpg", ".jpeg", ".png"):
        raise HTTPException(status_code=400, detail="Only JPG and PNG images supported")

    if not DEMO_PIPELINE_DIR.exists():
        raise HTTPException(status_code=500, detail="Detection pipeline folder not found")

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
            dir=DEMO_PIPELINE_DIR
        ) as temp:
            temp.write(image_data)
            temp_path = Path(temp.name)

        env = os.environ.copy()
        env["PYTHONPATH"] = (
            str(DEMO_VISION_DIR)
            + os.pathsep
            + env.get("PYTHONPATH", "")
        )

        process = await asyncio.create_subprocess_exec(
            "python",
            "main.py",
            str(temp_path),
            "--api=http://127.0.0.1:8001",
            "--noshow",
            cwd=str(DEMO_PIPELINE_DIR),
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=120
        )

        output = stdout.decode(errors="replace")
        errors = stderr.decode(errors="replace")

        if process.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=output + "\n" + errors
            )

        return {
            "status": "processed",
            "output": output,
            "errors": errors
        }

    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Image processing timed out")

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
   
app.mount("/dashboard", StaticFiles(directory=FRONTEND_DIR, html=True), name="dashboard")
