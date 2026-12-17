import sys
import cv2
from warp import warp_board
from slots import load_slots, cars_to_slots
from detect_stub import detect

img = cv2.imread(sys.argv[1])
cars = detect(img)
flat, M = warp_board(img)
slots = load_slots()
result = cars_to_slots(cars, M, slots)
for c in cars:
    x1, y1, x2, y2 = c["box"]
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
    print("car", c["track_id"], "->", result[c["track_id"]][0])
cv2.imwrite("realtest_out.png", img)