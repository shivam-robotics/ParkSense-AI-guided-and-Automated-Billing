import cv2

img = cv2.imread("marker.png")
if img is None:
    raise SystemExit("marker.png not found in this folder")

names = ["DICT_4X4_50", "DICT_5X5_50", "DICT_6X6_50", "DICT_7X7_50",
         "DICT_ARUCO_ORIGINAL", "DICT_APRILTAG_16h5", "DICT_APRILTAG_36h11"]

for name in names:
    d = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))
    det = cv2.aruco.ArucoDetector(d, cv2.aruco.DetectorParameters())
    corners, ids, _ = det.detectMarkers(img)
    count = 0 if ids is None else len(ids)
    print(name, "->", count, "found", [] if ids is None else ids.flatten())