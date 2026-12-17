import cv2
import numpy as np

DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
DETECTOR = cv2.aruco.ArucoDetector(DICT, cv2.aruco.DetectorParameters())
W, H = 900, 600
DST = np.float32([[0, 0], [W, 0], [W, H], [0, H]])

def find_corners(frame):
    corners, ids, _ = DETECTOR.detectMarkers(frame)
    if ids is None or len(ids) == 0:
        return None
    found = {}
    for c, i in zip(corners, ids.flatten()):
        if int(i) in (0, 1, 2, 3):
            found[int(i)] = c[0][int(i)]
    if not all(k in found for k in (0, 1, 2, 3)):
        return None
    return np.float32([found[0], found[1], found[2], found[3]])

def warp_board(frame):
    src = find_corners(frame)
    if src is None:
        return None, None
    M = cv2.getPerspectiveTransform(src, DST)
    flat = cv2.warpPerspective(frame, M, (W, H))
    return flat, M