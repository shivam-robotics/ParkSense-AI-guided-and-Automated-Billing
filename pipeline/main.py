import os
import sys
import cv2
import api
from warp import warp_board
from slots import load_slots, cars_to_slots
from smoothing import SlotSmootherWindow
from plates import crop_plate, read_plate, VARIANTS
from plate_fix import add_read, best_plate, votes

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
SOURCE = ARGS[0] if ARGS else "0"
USE_STUB = "--stub" in sys.argv
SHOW = "--noshow" not in sys.argv
FLIP = "--flip" in sys.argv
ROTATE = "--rotate" in sys.argv
api.BASE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--api=")),
                "http://127.0.0.1:8000")
ENTRY_ZONE = (0, 220, 125, 380)

if USE_STUB:
    from detect_stub import detect
else:
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vision"))
    from detect import detect

def get_frames(source):
    if source.lower().endswith((".jpg", ".png")):
        img = cv2.imread(source)
        for _ in range(40):
            yield img.copy()
        return
    if source.isdigit():
        cap = cv2.VideoCapture(int(source), cv2.CAP_DSHOW) if os.name == "nt" \
            else cv2.VideoCapture(int(source))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    else:
        cap = cv2.VideoCapture(source)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if ROTATE:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        yield cv2.flip(frame, 1) if FLIP else frame

def in_zone(pt, z):
    return z[0] <= pt[0] <= z[2] and z[1] <= pt[1] <= z[3]

def read_by_voting(frame, box, tid, tries):
    for m, s, k in VARIANTS[:tries]:
        p = read_plate(crop_plate(frame, box, m, s, k))[0]
        if p:
            add_read(tid, p)
    return best_plate(tid)

slots = load_slots()
smoother = SlotSmootherWindow(15, 12)
plate_of, slot_plate, entered, M, msg = {}, {}, set(), None, ""
for i, frame in enumerate(get_frames(SOURCE)):
    flat, new_M = warp_board(frame)
    if new_M is not None:
        M = new_M
    if M is None:
        if i % 30 == 0:
            print("markers not found - check camera view (try --flip)")
        continue
    cars = detect(frame)
    where = cars_to_slots(cars, M, slots)
    seen = {}
    for c in cars:
        tid = c["track_id"]
        slot, pt = where[tid]
        if slot:
            seen[slot] = c
        elif in_zone(pt, ENTRY_ZONE) and tid not in plate_of:
            m, s, k = VARIANTS[i % len(VARIANTS)]
            p = read_plate(crop_plate(frame, c["box"], m, s, k))[0]
            if p:
                add_read(tid, p)
            n = sum(votes.get(tid, {}).values())
            msg = f"Reading car {tid}: {best_plate(tid)} ({n} votes)"
            if n >= 3:
                plate = best_plate(tid)
                plate_of[tid] = plate
                if plate in entered:
                   msg = f"{plate}: already recognized"
                else:
                  entered.add(plate)
                  msg = f"{plate}: plate recognized"
                print(msg)
    for status, slot in smoother.update(set(seen)):
        if status == "parked":
            c = seen[slot]
            tid = c["track_id"]
            plate = plate_of.get(tid) or read_by_voting(frame, c["box"], tid, len(VARIANTS))
            slot_plate[slot] = plate
        else:
            plate = slot_plate.pop(slot, None)
            entered.discard(plate)
        print(status, slot, plate)
        api.post_event(plate or "", slot, status)

        if not plate:
          print("Occupancy updated without plate for", slot)
    

    for slot, c in seen.items():
        x1, y1, x2, y2 = c["box"]
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, slot, (x1, y1 - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    cv2.putText(frame, msg, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

    if i % 2 == 0:
        api.post_frame(frame)

    if SHOW:
        cv2.imshow("ParkSense", cv2.resize(frame, None, fx=0.5, fy=0.5))
        if cv2.waitKey(1) == ord("q"):
            break

print("done")
