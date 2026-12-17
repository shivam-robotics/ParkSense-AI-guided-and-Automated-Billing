import cv2
import numpy as np
from wrap import warp_board
from slots import load_slots, draw_slots, cars_to_slots

img = cv2.imread("marker.png")
flat, M = warp_board(img)
inv = np.linalg.inv(M)

def fake_box(fx, fy, half=40):
    c = cv2.perspectiveTransform(np.float32([[[fx, fy]]]), inv)[0][0]
    return [int(c[0] - half), int(c[1] - half), int(c[0] + half), int(c[1] + half)]

cars = [{"track_id": 1, "box": fake_box(540, 140)},
        {"track_id": 2, "box": fake_box(180, 460)},
        {"track_id": 3, "box": fake_box(450, 300)}]

slots = load_slots()
result = cars_to_slots(cars, M, slots)
for tid, (slot, p) in result.items():
    print("car", tid, "->", slot)
    cv2.circle(flat, (int(p[0]), int(p[1])), 8, (0, 0, 255), -1)
for c in cars:
    x1, y1, x2, y2 = c["box"]
    cv2.rectangle(img, (x1, y1), (x2, y2), (255, 0, 0), 2)
cv2.imshow("camera", img)
cv2.imshow("flat", draw_slots(flat, slots))
cv2.waitKey(0)