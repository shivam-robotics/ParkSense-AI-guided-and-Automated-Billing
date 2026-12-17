import sys
import cv2
from warp import warp_board
from slots import load_slots, cars_to_slots, draw_slots
from detect_stub import detect

ZONE = (0, 220, 125, 380)
src = sys.argv[1]
still = cv2.imread(src) if src.lower().endswith((".jpg", ".png")) else None
cap = None if still is not None else cv2.VideoCapture(int(src) if src.isdigit() else src)
slots = load_slots()
while True:
    if still is not None:
        frame = still.copy()
    else:
        ok, frame = cap.read()
        if not ok:
            break
    flat, M = warp_board(frame)
    if flat is None:
        print("markers not found")
        break
    cars = detect(frame)
    for tid, (slot, pt) in cars_to_slots(cars, M, slots).items():
        x, y = int(pt[0]), int(pt[1])
        cv2.circle(flat, (x, y), 8, (0, 0, 255), -1)
        cv2.putText(flat, f"{tid}:{slot} ({x},{y})", (x + 10, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    cv2.rectangle(flat, (ZONE[0], ZONE[1]), (ZONE[2], ZONE[3]), (255, 0, 255), 2)
    cv2.imshow("zone check", draw_slots(flat, slots))
    if cv2.waitKey(1) == ord("q"):
        break