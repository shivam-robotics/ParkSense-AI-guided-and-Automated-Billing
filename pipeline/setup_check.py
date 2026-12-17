import importlib
import os
import sys

def ok(name, good, extra=""):
    print(("[OK]   " if good else "[FAIL] ") + name, extra)

print("Python", sys.version.split()[0])
try:
    import cv2
    ok("OpenCV + ArUco", hasattr(cv2.aruco, "ArucoDetector"), cv2.__version__)
except Exception as e:
    cv2 = None
    ok("OpenCV", False, str(e))
for mod in ("numpy", "requests", "rapidocr_onnxruntime", "ultralytics"):
    try:
        importlib.import_module(mod)
        ok(mod, True)
    except Exception as e:
        ok(mod, False, str(e)[:60])
here = os.path.dirname(os.path.abspath(__file__))
ok("vision/best.pt found", os.path.exists(os.path.join(here, "..", "vision", "best.pt")))
ok("vision/detect.py found", os.path.exists(os.path.join(here, "..", "vision", "detect.py")))
ok("pipeline/slots.json found", os.path.exists(os.path.join(here, "slots.json")))
if cv2 is not None:
    for i in range(3):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) if os.name == "nt" else cv2.VideoCapture(i)
        good, frame = cap.read() if cap.isOpened() else (False, None)
        ok(f"camera index {i}", good, f"{frame.shape[1]}x{frame.shape[0]}" if good else "")
        cap.release()
try:
    import requests
    ok("backend reachable", requests.get("http://127.0.0.1:8000/slots", timeout=2).ok)
except Exception:
    ok("backend reachable", False, "(start the backend first)")