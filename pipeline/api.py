import requests

BASE = "http://127.0.0.1:8001"

def post_entry(plate, track_id):
    try:
        r = requests.post(f"{BASE}/entry",
                          json={"plate": plate, "track_id": track_id}, timeout=3)
        return r.json().get("assigned_slot")
    except Exception as e:
        print("entry failed:", e)
        return None

def post_event(plate, slot_id, status):
    try:
        r = requests.post(f"{BASE}/event",
                          json={"plate": plate, "slot_id": slot_id,
                                "status": status}, timeout=3)
        return r.ok
    except Exception as e:
        print("event failed:", e)
        return False

def post_frame(frame):
    try:
        import cv2

        ok, encoded = cv2.imencode(
            ".jpg", frame,
            [cv2.IMWRITE_JPEG_QUALITY, 70]
        )

        if not ok:
            return False

        r = requests.post(
            f"{BASE}/camera/frame",
            data=encoded.tobytes(),
            headers={"Content-Type": "image/jpeg"},
            timeout=2
        )

        return r.ok

    except Exception as e:
        print("Frame upload failed:", e)
        return False
