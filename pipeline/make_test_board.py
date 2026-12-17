import cv2
import numpy as np

d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
canvas = np.full((600, 900, 3), 255, np.uint8)
size = 100
pos = {0: (20, 20), 1: (780, 20), 2: (780, 480), 3: (20, 480)}
for i, (x, y) in pos.items():
    m = cv2.aruco.generateImageMarker(d, i, size)
    canvas[y:y+size, x:x+size] = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)

flat_corners = np.float32([[0, 0], [900, 0], [900, 600], [0, 600]])
tilted_corners = np.float32([[80, 60], [820, 20], [880, 560], [30, 520]])
M = cv2.getPerspectiveTransform(flat_corners, tilted_corners)
tilted = cv2.warpPerspective(canvas, M, (900, 600), borderValue=(200, 200, 200))
cv2.imwrite("marker.png", tilted)
print("saved board.png")