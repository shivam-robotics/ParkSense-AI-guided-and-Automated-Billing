import json
import cv2
import numpy as np

COLS = [137, 303, 469, 635]
SLOT_W = 129
ROWS = [(3, 197), (403, 597)]

def make_slots():
    slots = {}
    for i in range(8):
        x = COLS[i % 4]
        y1, y2 = ROWS[i // 4]
        poly = [[x, y1], [x + SLOT_W, y1], [x + SLOT_W, y2], [x, y2]]
        slots[f"S{i + 1}"] = {"polygon": poly,
                              "center": [x + SLOT_W // 2, (y1 + y2) // 2]}
    slots["entry"] = {"point": [64, 300]}
    slots["exit"] = {"point": [853, 300]}
    return slots

def save_slots(slots, path="slots.json"):
    with open(path, "w") as f:
        json.dump(slots, f, indent=2)

def load_slots(path="slots.json"):
    with open(path) as f:
        return json.load(f)

def draw_slots(img, slots):
    for name, s in slots.items():
        if "polygon" in s:
            pts = np.array(s["polygon"], np.int32)
            cv2.polylines(img, [pts], True, (0, 160, 0), 2)
            cx, cy = s["center"]
            cv2.putText(img, name, (cx - 20, cy + 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        else:
            x, y = s["point"]
            cv2.circle(img, (x, y), 10, (255, 0, 0), -1)
            cv2.putText(img, name, (x - 20, y - 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    return img

def to_flat(point, M):
    p = np.float32([[point]])
    return cv2.perspectiveTransform(p, M)[0][0]

def slot_of(point, slots):
    px, py = float(point[0]), float(point[1])
    for name, s in slots.items():
        if "polygon" not in s:
            continue
        poly = np.array(s["polygon"], np.int32)
        if cv2.pointPolygonTest(poly, (px, py), False) >= 0:
            return name
    return None

def cars_to_slots(cars, M, slots):
    result = {}
    for car in cars:
        x1, y1, x2, y2 = car["box"]
        flat_pt = to_flat(((x1 + x2) / 2, (y1 + y2) / 2), M)
        result[car["track_id"]] = (slot_of(flat_pt, slots), flat_pt)
    return result

if __name__ == "__main__":
    from warp import warp_board
    save_slots(make_slots())
    img = cv2.imread("parksense_banner.png")
    if img is None:
        raise SystemExit("board.jpg not found - run make_test_photo.py first")
    flat, M = warp_board(img)
    if flat is None:
        raise SystemExit("Could not find all 4 markers")
    cv2.imshow("slots", draw_slots(flat, load_slots()))
    cv2.waitKey(0)