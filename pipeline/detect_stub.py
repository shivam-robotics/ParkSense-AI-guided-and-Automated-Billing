import cv2
import numpy as np
from warp import warp_board
from slots import make_slots

SLOTS = make_slots()

def detect(frame):
    flat, M = warp_board(frame)
    if flat is None:
        return []
    inv = np.linalg.inv(M)
    v = cv2.cvtColor(flat, cv2.COLOR_BGR2HSV)[:, :, 2]
    cars = []
    for n in range(1, 9):
        poly = np.array(SLOTS[f"S{n}"]["polygon"])
        x1, y1 = poly.min(axis=0) + 10
        x2, y2 = poly.max(axis=0) - 10
        mask = (v[y1:y2, x1:x2] > 65).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
        ys, xs = np.nonzero(mask)
        if len(xs) < 0.2 * mask.size:
            continue
        bx1, bx2 = xs.min() + x1, xs.max() + x1
        by1, by2 = ys.min() + y1, ys.max() + y1
        pts = np.float32([[[bx1, by1]], [[bx2, by1]], [[bx2, by2]], [[bx1, by2]]])
        o = cv2.perspectiveTransform(pts, inv).reshape(-1, 2)
        cars.append({"track_id": n, "box": [int(o[:, 0].min()), int(o[:, 1].min()),
                                            int(o[:, 0].max()), int(o[:, 1].max())]})
    return cars